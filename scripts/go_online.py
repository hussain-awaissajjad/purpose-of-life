"""Put Model D online from this laptop for free, and tell the app where to find it.

Usage:  python scripts/go_online.py            (keep this window open while people use it)
        python scripts/go_online.py --push     (also commits and pushes server.json to GitHub)

What it does:
1. starts the server (python scripts/serve.py) on port 8000: Model D + the whole web app;
2. starts a free Cloudflare quick tunnel, which gives a public https address;
3. writes that address into server.json, which the app reads at start-up (server_config_url
   in app/config.json points at this file on GitHub). Push it and every phone finds Model D.
Needs cloudflared:  winget install --id Cloudflare.cloudflared
"""

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

URL = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--push", action="store_true", help="git commit and push server.json")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()

    server = subprocess.Popen([sys.executable, "scripts/serve.py", "--port", str(args.port)])
    tunnel = subprocess.Popen(["cloudflared", "tunnel", "--url", f"http://localhost:{args.port}"],
                              stderr=subprocess.PIPE, text=True)
    url = None
    for line in tunnel.stderr:  # cloudflared prints the address in its log
        m = URL.search(line)
        if m:
            url = m.group(0)
            break
    if not url:
        server.terminate()
        sys.exit("cloudflared did not give an address. Is it installed? (see the top of this file)")
    Path("server.json").write_text(json.dumps({"server_url": url}, indent=1) + "\n")
    print(f"\nModel D is online at {url}\n  Web app (iPhone users): {url}\n  server.json updated.")
    if args.push:
        subprocess.run(["git", "add", "server.json"], check=True)
        subprocess.run(["git", "commit", "-m", f"Server address {time.strftime('%d %b %H:%M')}"])
        subprocess.run(["git", "push"], check=True)
        print("  Pushed: phones will find Model D the next time the app starts.")
    print("Keep this window open. Press Ctrl+C to stop.")
    try:
        server.wait()
    except KeyboardInterrupt:
        pass
    finally:
        tunnel.terminate()
        server.terminate()


if __name__ == "__main__":
    main()
