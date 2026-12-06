import time

from prometheus_client import (
    CONTENT_TYPE_LATEST,
    Counter,
    Histogram,
    generate_latest,
)

REQUESTS = Counter(
    "http_requests_total",
    "Total HTTP requests served.",
    ["method", "route", "code"],
)

DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds.",
    ["method", "route"],
)


def _route_label(path):
    if path in ("/", "/healthz", "/metrics", "/notes"):
        return path
    if path.startswith("/notes/"):
        return "/notes/<id>"
    return "unmatched"


def instrument(handler_class):
    original_send_response = handler_class.send_response

    def send_response(self, code, message=None):
        self._metrics_code = code
        return original_send_response(self, code, message)

    handler_class.send_response = send_response

    def wrap_method(method):
        original_method = getattr(handler_class, "do_" + method)

        def measured(self):
            started = time.perf_counter()
            route = _route_label(self.path)

            if method == "GET" and self.path == "/metrics":
                body = generate_latest()
                self._metrics_code = 200
                self.send_response(200)
                self.send_header("Content-Type", CONTENT_TYPE_LATEST)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            else:
                original_method(self)

            code = str(getattr(self, "_metrics_code", 500))
            REQUESTS.labels(method, route, code).inc()
            DURATION.labels(method, route).observe(time.perf_counter() - started)

        setattr(handler_class, "do_" + method, measured)

    wrap_method("GET")
    wrap_method("POST")