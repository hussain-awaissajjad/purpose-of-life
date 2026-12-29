"""go_online.py: the tunnel's log is read all the time, and the address is checked before use."""

import http.server
import json
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import go_online as g  # noqa: E402

FAKE = """
import sys, time
for i in range(30): print("INF startup " + "x" * 120, file=sys.stderr, flush=True)
print("INF |  https://dog-surely-test.trycloudflare.com  |", file=sys.stderr, flush=True)
print("INF Registered tunnel connection connIndex=0", file=sys.stderr, flush=True)
for i in range(3000): print("ERR request " + "y" * 150, file=sys.stderr, flush=True)
open(sys.argv[1], "w").write("done")
time.sleep(30)
"""


def test_tunnel_log_is_read_so_cloudflared_never_blocks(tmp_path):
    script, done = tmp_path / "fake_cloudflared.py", tmp_path / "done"
    script.write_text(FAKE)
    t = g.Tunnel([sys.executable, str(script), str(done)])
    try:
        assert t.got_url.wait(10) and t.url == "https://dog-surely-test.trycloudflare.com"
        assert t.ready.wait(10) and t.connections == 1
        deadline = time.time() + 15  # about 450 KB of log: more than any pipe holds unread
        while not done.exists() and time.time() < deadline:
            time.sleep(0.1)
        assert done.exists(), "cloudflared blocked writing its log"
        assert "ERR request" in t.log()
    finally:
        t.stop()


def _server(answer):
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = json.dumps(answer).encode()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass
    srv = http.server.HTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def test_check_public_and_port_busy():
    ok = {"status": "ok", "writer": {"ready": False, "why": "no key found"}, "listen": {}}
    srv = _server(ok)
    try:
        port = srv.server_address[1]
        assert g.port_busy(port)
        h, why = g.check_public(f"http://127.0.0.1:{port}", tries=1, wait=0)
        assert h == ok and why == ""
        assert "OFF (no key found)" in g.describe(h)[0]
    finally:
        srv.shutdown()
        srv.server_close()
    assert not g.port_busy(port)
    h, why = g.check_public(f"http://127.0.0.1:{port}", tries=1, wait=0)
    assert h is None and why
