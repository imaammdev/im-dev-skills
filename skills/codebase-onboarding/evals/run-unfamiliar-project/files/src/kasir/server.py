import argparse
import json
import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from kasir import receipts


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("content-type", "application/json")
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            receipts.conn()
            return self._send(200, {"ok": True})
        m = re.fullmatch(r"/receipts/(\d+)", self.path)
        if m:
            r = receipts.get(int(m.group(1)))
            return self._send(200, r) if r else self._send(404, {"error": "not found"})
        self._send(404, {"error": "not found"})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8080)
    port = ap.parse_args().port
    print(f"kasir listening on :{port}", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), Handler).serve_forever()


if __name__ == "__main__":
    main()
