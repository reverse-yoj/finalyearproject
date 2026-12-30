"""A pretend ESP32 for testing before the hardware arrives.
Run:  python -m blinktalk.fake_esp32      then open http://127.0.0.1:8032
It answers the same addresses as firmware/blinktalk_esp32."""
import json
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import requests

PORT = 8032

PAGE = """<!doctype html><meta charset="utf-8"><title>Fake ESP32</title>
<style>body{font:18px system-ui;text-align:center;margin-top:8vh;background:#f4f4f4;color:#222}
#led{width:120px;height:120px;border-radius:50%;margin:24px auto;background:#555}
.alerting #led{background:#e00000;box-shadow:0 0 50px #e00000}
button{font-size:22px;padding:16px 32px}</style>
<h1>Fake ESP32 bedside unit</h1><div id="led"></div><p id="text"></p>
<button onclick="fetch('/button').then(show)">Press nurse button</button>
<script>async function show(){try{const s=await(await fetch('/status')).json();
document.body.className=s.state;document.getElementById('text').textContent=
s.state=='alerting'?'LED ON, buzzer beeping':s.state=='acknowledged'?'Acknowledged':'Waiting'}
catch(e){document.getElementById('text').textContent='Not running'}}
setInterval(show,500);show()</script>"""


class Unit:
    """The same three states as the real board."""

    def __init__(self):
        self.state, self.id = "idle", 0
        self.lock = threading.Lock()

    def handle(self, path: str, query: dict):
        with self.lock:
            if path == "/alert":
                self.state, self.id = "alerting", int(query.get("id", ["0"])[0])
            elif path == "/clear":
                self.state = "idle"
            elif path == "/button":
                if self.state == "alerting":
                    self.state = "acknowledged"
            elif path != "/status":
                return None
            return {"state": self.state, "id": self.id}


def make_server(port: int = PORT) -> ThreadingHTTPServer:
    unit = Unit()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            url = urlparse(self.path)
            if url.path == "/":
                return self._send(200, "text/html; charset=utf-8", PAGE)
            try:
                result = unit.handle(url.path, parse_qs(url.query))
            except ValueError:
                return self._send(400, "application/json", '{"error":"bad id"}')
            if result is None:
                return self._send(404, "application/json", '{"error":"not found"}')
            if url.path != "/status":
                print(f"{url.path}: {result['state']}", flush=True)
            self._send(200, "application/json", json.dumps(result))

        def _send(self, code, kind, body):
            data = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, *_args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    server.unit = unit
    return server


def main():
    address = f"http://127.0.0.1:{PORT}"
    try:
        requests.get(address + "/status", timeout=1)
        print(f"The fake ESP32 is already running at {address}")
        webbrowser.open(address)
        return
    except requests.RequestException:
        pass
    server = make_server()
    print(f"Fake ESP32 running at {address}\nKeep this window open. Ctrl+C stops it.", flush=True)
    webbrowser.open(address)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
