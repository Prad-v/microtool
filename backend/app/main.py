import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from app.api.routes import approvals, audit as audit_routes
from app.api.routes import runs, schedules, scripts, tools, workflows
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

# CORS middleware - allow frontend origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://microtool.internal.example.com",
        "http://microtool.internal.example.com:8080",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(workflows.router)
app.include_router(runs.router)
app.include_router(audit_routes.router)
app.include_router(approvals.router)
app.include_router(schedules.router)
app.include_router(tools.router)
app.include_router(scripts.router)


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

