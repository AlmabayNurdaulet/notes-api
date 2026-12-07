from prometheus_client import CollectorRegistry, Counter, Histogram, generate_latest

_registry = CollectorRegistry()
_requests = Counter(
    "notes_api_requests_total",
    "Total HTTP requests handled by notes-api",
    ("method", "route", "code"),
    registry=_registry,
)
_duration = Histogram(
    "notes_api_request_duration_seconds",
    "HTTP request duration in seconds",
    ("method", "route"),
    registry=_registry,
)


class Metrics:
    @staticmethod
    def observe(method, route, code, duration):
        _requests.labels(method=method, route=route, code=str(code)).inc()
        _duration.labels(method=method, route=route).observe(duration)

    @staticmethod
    def registry():
        return generate_latest(_registry)


instrument = Metrics()
