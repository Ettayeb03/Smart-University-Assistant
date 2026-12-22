from time import perf_counter
from prometheus_client import Counter, Histogram, generate_latest, CONTENT_TYPE_LATEST
from starlette.responses import Response

REQUESTS = Counter("http_requests_total", "HTTP requests", ["status"])
DURATION = Histogram("http_request_duration_seconds", "HTTP request duration")

def install_monitoring(app):
    @app.middleware("http")
    async def metrics_middleware(request, call_next):
        if request.url.path == "/metrics":
            return await call_next(request)
        start = perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
            return response
        finally:
            REQUESTS.labels(str(status)).inc()
            DURATION.observe(perf_counter() - start)

    @app.get("/metrics", include_in_schema=False)
    def metrics():
        return Response(generate_latest(), headers={"Content-Type": CONTENT_TYPE_LATEST})
