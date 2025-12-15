import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from app.api.routes import approvals, audit as audit_routes
from app.api.routes import runs, schedules, tools, workflows
from app.db.session import Base, engine
from app.obs import metrics

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # For dev/test convenience. Production should run Alembic migrations.
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(title="Workflow API", version="0.1.0", lifespan=lifespan)

app.include_router(workflows.router)
app.include_router(runs.router)
app.include_router(audit_routes.router)
app.include_router(approvals.router)
app.include_router(schedules.router)
app.include_router(tools.router)


class MetricsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        response: Response = await call_next(request)
        try:
            metrics.http_requests_total.labels(request.method, request.url.path, str(response.status_code)).inc()
        except Exception:  # swallow metrics errors
            pass
        return response


app.add_middleware(MetricsMiddleware)


@app.get("/healthz")
async def healthcheck() -> dict:
    return {"status": "ok"}


@app.get("/metrics")
async def metrics_endpoint():
    data = metrics.render_prometheus()
    return Response(content=data, media_type="text/plain; version=0.0.4")

