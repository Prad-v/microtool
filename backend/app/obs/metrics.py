from prometheus_client import Counter, CollectorRegistry, generate_latest

registry = CollectorRegistry()

http_requests_total = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "path", "status"],
    registry=registry,
)


def render_prometheus() -> bytes:
    return generate_latest(registry)

