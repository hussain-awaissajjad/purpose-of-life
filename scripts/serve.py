"""Start the Purpose of Life app.

Usage (from the project folder, with .venv active):
    python scripts/serve.py
Then open http://127.0.0.1:8000 in your browser. Stop with Ctrl+C.

To open it on your phone (same Wi-Fi): python scripts/serve.py --phone
then open http://<your laptop's IP>:8000 on the phone (find the IP with: ipconfig).
"""

from __future__ import annotations

import argparse

import uvicorn

from pol.listen import Listener
from pol.writer import writer_status


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--phone", action="store_true", help="also reachable from your phone on Wi-Fi")
    ap.add_argument("--port", type=int, default=8000)
    args = ap.parse_args()
    host = "0.0.0.0" if args.phone else "127.0.0.1"
    status = writer_status()
    print("Short answers: " + (f"on, by {status['provider']} ({status['model']})" if status["ready"]
                               else f"off ({status['why']})"))
    listen = Listener().status()
    print("Listening (the checker's microphone): "
          + (f"loading {listen['model']} in the background (the first time it downloads its model)"
             if "loads when" in listen["why"] else f"off ({listen['why']})"))
    print(f"Loading the model (BGE-M3 can take 10-30 seconds)... then open http://127.0.0.1:{args.port}")
    uvicorn.run("pol.api:app", host=host, port=args.port)


if __name__ == "__main__":
    main()
