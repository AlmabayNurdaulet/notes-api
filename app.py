from http.server import BaseHTTPRequestHandler, HTTPServer
import os
import time

from metrics_setup import instrument


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/metrics":
            body = instrument.registry().encode()
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; version=0.0.4; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        started = time.perf_counter()
        route = "/healthz" if self.path == "/healthz" else "/"
        code = 200
        body = b"ok\n" if route == "/healthz" else b"notes-api\n"
        self.send_response(code)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)
        instrument.observe("GET", route, code, time.perf_counter() - started)

    def do_POST(self):
        started = time.perf_counter()
        self.send_response(201)
        self.send_header("Content-Length", "0")
        self.end_headers()
        instrument.observe("POST", "/", 201, time.perf_counter() - started)

    def log_message(self, fmt, *args):
        pass


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    print(f"Starting on port {port}")
    HTTPServer(("0.0.0.0", port), Handler).serve_forever()
