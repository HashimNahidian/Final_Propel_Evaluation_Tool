import logging
import time
import uuid
from urllib.parse import urlparse

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from config import settings
from db import SessionLocal
from logging_utils import configure_logging
from models import AuditLog
from routers import auth, instructor, manager, supervisor
from security import decode_access_token


app = FastAPI(title="Propel Swim Academy Evaluation API", version="1.0.0")
configure_logging()
logger = logging.getLogger("propel.api")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.trusted_hosts)

app.include_router(auth.router)
app.include_router(manager.router)
app.include_router(supervisor.router)
app.include_router(instructor.router)

SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
CSRF_EXEMPT_PATHS = {"/auth/login", "/auth/bootstrap-manager"}


def _build_csp_connect_src() -> str:
    connect_sources = {"'self'"}
    for origin in settings.cors_origins:
        parsed = urlparse(origin)
        if parsed.scheme and parsed.netloc:
            connect_sources.add(f"{parsed.scheme}://{parsed.netloc}")
            if parsed.scheme == "https":
                connect_sources.add(f"wss://{parsed.netloc}")
            elif parsed.scheme == "http":
                connect_sources.add(f"ws://{parsed.netloc}")
    if settings.app_env != "production":
        connect_sources.update(
            {
                "http://127.0.0.1:8000",
                "http://localhost:8000",
                "ws://127.0.0.1:5173",
                "ws://localhost:5173",
            }
        )
    return " ".join(sorted(connect_sources))


@app.middleware("http")
async def request_logging_and_audit(request, call_next):
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > settings.max_request_size_bytes:
        return JSONResponse(status_code=413, content={"detail": "Request body too large"})
    if not content_length and request.method not in SAFE_METHODS:
        request_body = await request.body()
        if len(request_body) > settings.max_request_size_bytes:
            return JSONResponse(status_code=413, content={"detail": "Request body too large"})

    auth_cookie = request.cookies.get(settings.access_cookie_name) or request.cookies.get(settings.refresh_cookie_name)
    if (
        request.method not in SAFE_METHODS
        and request.url.path not in CSRF_EXEMPT_PATHS
        and auth_cookie
        and not request.headers.get("authorization", "").lower().startswith("bearer ")
    ):
        csrf_cookie = request.cookies.get(settings.csrf_cookie_name)
        csrf_header = request.headers.get("x-csrf-token")
        if not csrf_cookie or not csrf_header or csrf_cookie != csrf_header:
            return JSONResponse(status_code=403, content={"detail": "CSRF validation failed"})

    request_id = str(uuid.uuid4())
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    client_ip = request.client.host if request.client else "unknown"
    logger.info(
        "request_complete",
        extra={
            "request_id": request_id,
            "method": request.method,
            "path": request.url.path,
            "status_code": response.status_code,
            "duration_ms": duration_ms,
            "client_ip": client_ip,
        },
    )

    if settings.enable_audit_log and request.url.path not in {"/health/live", "/health/ready"}:
        user_id = None
        auth_header = request.headers.get("authorization", "")
        if auth_header.lower().startswith("bearer "):
            token = auth_header.split(" ", 1)[1]
            try:
                payload = decode_access_token(token)
                user_id = int(payload.get("sub", "0"))
            except Exception:  # noqa: BLE001
                user_id = None
        with SessionLocal() as db:
            db.add(
                AuditLog(
                    user_id=user_id if user_id and user_id > 0 else None,
                    action="request",
                    method=request.method,
                    path=request.url.path[:255],
                    status_code=response.status_code,
                    client_ip=client_ip[:64],
                )
            )
            db.commit()
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Cache-Control"] = "no-store"
    if settings.app_env == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; "
        "img-src 'self' data:; "
        "style-src 'self' 'unsafe-inline'; "
        "script-src 'self'; "
        f"connect-src {_build_csp_connect_src()}; "
        "font-src 'self' data:; "
        "frame-ancestors 'none'; "
        "base-uri 'self'; "
        "form-action 'self'"
    )
    return response


@app.on_event("startup")
def validate_runtime_configuration() -> None:
    if settings.app_env == "production" and settings.secret_key == "dev-secret-change-in-production":
        raise RuntimeError("SECRET_KEY must be set in production")
    if settings.app_env == "production" and "*" in settings.cors_origins:
        raise RuntimeError("CORS_ORIGINS cannot contain wildcard in production")
    if settings.app_env == "production" and "*" in settings.trusted_hosts:
        raise RuntimeError("TRUSTED_HOSTS cannot contain wildcard in production")
    if settings.app_env == "production" and not settings.auth_cookie_secure:
        raise RuntimeError("AUTH_COOKIE_SECURE must be true in production")
    if settings.app_env == "production" and settings.allow_bootstrap_manager:
        raise RuntimeError("ALLOW_BOOTSTRAP_MANAGER must be false in production")
    if not settings.cors_origins:
        raise RuntimeError("CORS_ORIGINS must include at least one allowed origin")
    if not settings.trusted_hosts:
        raise RuntimeError("TRUSTED_HOSTS must include at least one allowed host")
    if settings.max_request_size_bytes <= 0:
        raise RuntimeError("MAX_REQUEST_SIZE_BYTES must be greater than zero")
    if settings.auth_cookie_samesite not in {"lax", "strict", "none"}:
        raise RuntimeError("AUTH_COOKIE_SAMESITE must be one of: lax, strict, none")
    if settings.auth_cookie_samesite == "none" and not settings.auth_cookie_secure:
        raise RuntimeError("AUTH_COOKIE_SECURE must be true when AUTH_COOKIE_SAMESITE=none")


@app.get("/")
def root() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/live")
def live() -> dict[str, str]:
    return {"status": "alive"}


@app.get("/health/ready")
def ready() -> dict[str, str]:
    with SessionLocal() as db:
        db.execute(text("SELECT 1"))
    return {"status": "ready"}
