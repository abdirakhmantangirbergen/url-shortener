import hashlib
import json
import os
import signal
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

url_db = {}

REQUESTS = Counter(
    "http_requests_total",
    "Requests served, by method, route and status code.",
    ["method", "route", "code"],
)

DURATION = Histogram(
    "http_request_duration_seconds",
    "Time to answer a request, in seconds.",
    ["method", "route"],
)

ROUTES = {"/", "/healthz", "/metrics", "/shorten"}


class ShortenerHandler(BaseHTTPRequestHandler):
    def _send_response(self, status, content_type, body):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _record(self, method, route, status, start):
        seconds = time.perf_counter() - start
        REQUESTS.labels(method, route, str(status)).inc()
        DURATION.labels(method, route).observe(seconds)
        print(
            json.dumps(
                {
                    "level": "info",
                    "msg": "request",
                    "method": method,
                    "route": route,
                    "status": status,
                    "duration_s": round(seconds, 4),
                }
            ),
            flush=True,
        )

    def do_GET(self):
        start = time.perf_counter()
        if self.path == "/":
            msg = os.environ.get("GREETING", "URL Shortener API is running")
            status, route = 200, "/"
            self._send_response(
                status, "application/json", json.dumps({"message": msg}).encode("utf-8")
            )
        elif self.path == "/healthz":
            status, route = 200, "/healthz"
            self._send_response(status, "application/json", b'{"status": "ok"}')
        elif self.path == "/metrics":
            status, route = 200, "/metrics"
            self._send_response(status, CONTENT_TYPE_LATEST, generate_latest())
        else:
            short_id = self.path.lstrip("/")
            if short_id in url_db:
                status, route = 307, "/{short_id}"
                self.send_response(status)
                self.send_header("Location", url_db[short_id])
                self.end_headers()
            else:
                status, route = 404, "unmatched"
                self._send_response(status, "application/json", b'{"error": "Not found"}')
        self._record("GET", route, status, start)

    def do_POST(self):
        start = time.perf_counter()
        if self.path == "/shorten":
            route = "/shorten"
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length)
            try:
                data = json.loads(body)
                original_url = data.get("url")
                if not original_url:
                    status = 400
                    self._send_response(
                        status, "application/json", b'{"error": "Missing url"}'
                    )
                else:
                    short_id = hashlib.sha256(original_url.encode()).hexdigest()[:6]
                    url_db[short_id] = original_url
                    resp = json.dumps({"short_id": short_id, "original_url": original_url})
                    status = 200
                    self._send_response(status, "application/json", resp.encode("utf-8"))
            except json.JSONDecodeError:
                status = 400
                self._send_response(
                    status, "application/json", b'{"error": "Invalid JSON"}'
                )
        else:
            status, route = 404, "unmatched"
            self._send_response(status, "application/json", b'{"error": "Not found"}')
        self._record("POST", route, status, start)

    def log_message(self, *args):
        pass


def run(server_class=HTTPServer, handler_class=ShortenerHandler):
    signal.signal(signal.SIGTERM, lambda signum, frame: sys.exit(0))
    port = int(os.environ.get("PORT", 8080))
    server_address = ("0.0.0.0", port)
    httpd = server_class(server_address, handler_class)
    print(
        json.dumps({"level": "info", "msg": f"url-shortener listening on 0.0.0.0:{port}"}),
        flush=True,
    )
    httpd.serve_forever()


if __name__ == "__main__":
    run()
