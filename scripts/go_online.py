"""Put the laptop's server online for free, so the phone app gets short answers and the microphone.

Usage:  python scripts/go_online.py            (keep this window open while people use it)
        python scripts/go_online.py --push     (also commits and pushes server.json to GitHub)

What it does:
1. starts the server (python scripts/serve.py) on port 8000 and waits until it has loaded;
2. starts a free Cloudflare quick tunnel, which gives a public https address;
3. checks that address from the internet, then prints it: paste it into the app
   (Library > Your laptop > Connect). It also goes into server.json (see --push).
Needs cloudflared:  winget install --id Cloudflare.cloudflared
"""

from __future__ import annotations

import argparse
import collections
import glob
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.request
from pathlib import Path

URL = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")
REGISTERED = "Registered tunnel connection"
AGENT = {"User-Agent": "purpose-of-life/go_online"}


def find_cloudflared() -> str | None:
    """cloudflared on the PATH, or where winget puts it (a terminal opened before the install
    does not see the new PATH yet)."""
    found = shutil.which("cloudflared")
    if found:
        return found
    local = os.environ.get("LOCALAPPDATA", "")
    winget = os.path.join(local, "Microsoft", "WinGet")
    places = [r"C:\Program Files (x86)\cloudflared\cloudflared.exe",
              r"C:\Program Files\cloudflared\cloudflared.exe",
              os.path.join(winget, "Links", "cloudflared.exe")]
    places += glob.glob(os.path.join(winget, "Packages", "Cloudflare.cloudflared*", "*.exe"))
    return next((p for p in places if p and os.path.isfile(p)), None)


def health(url: str, timeout: float = 10) -> dict:
    """The server's /health answer, or an exception saying why there is none."""
    req = urllib.request.Request(url.rstrip("/") + "/health", headers=AGENT)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.load(r)


def port_busy(port: int) -> bool:
    with socket.socket() as s:
        return s.connect_ex(("127.0.0.1", port)) == 0


def wait_for_server(port: int, server: subprocess.Popen, limit: float = 1800) -> dict | None:
    """Wait until the local server answers (it loads the model first). None if it stopped."""
    deadline = time.time() + limit
    while time.time() < deadline:
        if server.poll() is not None:
            return None
        try:
            h = health(f"http://127.0.0.1:{port}", timeout=3)
            if h.get("status") == "ok":
                return h
        except Exception:  # not listening yet
            pass
        time.sleep(1.5)
    return None


class Tunnel:
    """cloudflared, with its log read all the time. If nobody reads it, the pipe fills up
    (a few KB on Windows) and cloudflared stops answering: the phone then gets nothing."""

    def __init__(self, cmd: list[str]):
        self.proc = subprocess.Popen(cmd, stderr=subprocess.PIPE, stdout=subprocess.DEVNULL,
                                     text=True, encoding="utf-8", errors="replace")
        self.url: str | None = None
        self.connections = 0
        self.tail: collections.deque[str] = collections.deque(maxlen=25)
        self.got_url = threading.Event()
        self.ready = threading.Event()
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self) -> None:
        for line in self.proc.stderr:
            self.tail.append(line.rstrip())
            m = URL.search(line)
            if m and not self.url:
                self.url = m.group(0)
                self.got_url.set()
            if REGISTERED in line:
                self.connections += 1
                self.ready.set()
        self.got_url.set()  # it stopped: wake anyone waiting
        self.ready.set()

    def log(self) -> str:
        return "\n".join("    " + t for t in list(self.tail)[-12:])

    def stop(self) -> None:
        if self.proc.poll() is None:
            self.proc.terminate()


def check_public(url: str, tries: int = 12, wait: float = 5) -> tuple[dict | None, str]:
    """Ask the public address for /health, as the phone will. (answer, last error)"""
    why = ""
    for _ in range(tries):
        try:
            h = health(url, timeout=15)
            if h.get("status") == "ok":
                return h, ""
            why = f"it answered something else: {str(h)[:80]}"
        except Exception as e:  # DNS not ready yet, 502/530 while the tunnel connects, ...
            why = str(e) or e.__class__.__name__
        time.sleep(wait)
    return None, why


def describe(h: dict) -> list[str]:
    w, li = h.get("writer") or {}, h.get("listen") or {}
    return [
        "  Short answers: " + (f"on, by {w.get('provider')} ({w.get('model')})" if w.get("ready")
                               else f"OFF ({w.get('why', 'unknown')}): add the key to .env"),
        "  Microphone:    " + ("on" if li.get("ready") else f"not ready yet ({li.get('why', '')})"),
    ]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--push", action="store_true", help="git commit and push server.json")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()

    cloudflared = find_cloudflared()
    if not cloudflared:
        sys.exit("cloudflared is not installed (it makes the free https address).\n"
                 "  1. winget install --id Cloudflare.cloudflared\n"
                 "  2. close VS Code and open it again, then run this script again.")
    if port_busy(args.port):  # something already there would answer instead of our server
        sys.exit(f"Port {args.port} is already in use: is serve.py or go_online.py already running "
                 "in another window? Close it (Ctrl+C) and run this again.")

    server = subprocess.Popen([sys.executable, "scripts/serve.py", "--port", str(args.port)])
    tunnel = None
    try:
        print("\nWaiting for the server to load (the first time can take a few minutes)...")
        if not wait_for_server(args.port, server):
            sys.exit("The server stopped while loading: read its error above.")
        print("The server is ready on this laptop. Starting the tunnel...")
        # 127.0.0.1, not localhost: on Windows localhost can mean the IPv6 address, where the
        # server is not listening. http2: some networks block the tunnel's default (QUIC, UDP).
        tunnel = Tunnel([cloudflared, "tunnel", "--no-autoupdate", "--protocol", "http2",
                         "--url", f"http://127.0.0.1:{args.port}"])
        tunnel.got_url.wait(90)
        if not tunnel.url:
            sys.exit("cloudflared gave no address. What it said:\n" + tunnel.log())
        tunnel.ready.wait(60)
        print("Checking the address from the internet, as the phone will...")
        h, why = check_public(tunnel.url)
        Path("server.json").write_text(json.dumps({"server_url": tunnel.url}, indent=1) + "\n")
        line = "=" * 64
        if h:
            print(f"\n{line}\n  ONLINE. Paste this into the app "
                  f"(Library > Your laptop > Connect):\n\n  {tunnel.url}\n")
            print("\n".join(describe(h)))
            print(line)
        else:
            print(f"\n{line}\n  The address is {tunnel.url}\n"
                  f"  but it did not answer from the internet: {why}\n"
                  "  Try it in the phone's browser: add /health to the address.\n"
                  "  What cloudflared said last:\n" + tunnel.log() + f"\n{line}")
        if args.push:
            subprocess.run(["git", "add", "server.json"], check=True)
            stamp = time.strftime("%d %b %H:%M")
            subprocess.run(["git", "commit", "-m", f"Server address {stamp}"])
            subprocess.run(["git", "push"], check=True)
            print("  Pushed: phones will find it the next time the app starts.")
        print("Keep this window open. Press Ctrl+C to stop. "
              "The address changes each time this starts.")
        while server.poll() is None:
            if tunnel.proc.poll() is not None:
                print("The tunnel stopped. What cloudflared said last:\n" + tunnel.log())
                print("Run python scripts/go_online.py again and paste its new address "
                      "into the app.")
                break
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        if tunnel:
            tunnel.stop()
        if server.poll() is None:
            server.terminate()


if __name__ == "__main__":
    main()
