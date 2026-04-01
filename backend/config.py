import os
from dataclasses import dataclass

from dotenv import load_dotenv


load_dotenv()


@dataclass(frozen=True)
class Settings:
    app_env: str
    database_url: str
    secret_key: str
    access_token_expire_minutes: int
    refresh_token_expire_minutes: int
    allow_bootstrap_manager: bool
    cors_origins: list[str]
    trusted_hosts: list[str]
    max_request_size_bytes: int
    login_rate_limit_count: int
    login_rate_limit_window_seconds: int
    account_lockout_threshold: int
    account_lockout_minutes: int
    suspicious_login_threshold: int
    suspicious_login_window_seconds: int
    enable_audit_log: bool
    auth_cookie_secure: bool
    auth_cookie_samesite: str
    csrf_cookie_name: str
    access_cookie_name: str
    refresh_cookie_name: str
    smtp_host: str | None
    smtp_port: int
    smtp_username: str | None
    smtp_password: str | None
    smtp_from_email: str | None
    smtp_use_tls: bool


def _bool_env(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _list_env(name: str, default: str) -> list[str]:
    raw = os.getenv(name, default)
    values = [item.strip() for item in raw.split(",")]
    return [item for item in values if item]


settings = Settings(
    app_env=os.getenv("APP_ENV", "development").lower(),
    database_url=os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg2://propel:propelpass@localhost:5432/propel_eval",
    ),
    secret_key=os.getenv("SECRET_KEY", "dev-secret-change-in-production"),
    access_token_expire_minutes=int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15")),
    refresh_token_expire_minutes=int(os.getenv("REFRESH_TOKEN_EXPIRE_MINUTES", "1440")),
    allow_bootstrap_manager=_bool_env("ALLOW_BOOTSTRAP_MANAGER", False),
    cors_origins=_list_env(
        "CORS_ORIGINS",
        "http://127.0.0.1:5173,http://localhost:5173",
    ),
    trusted_hosts=_list_env(
        "TRUSTED_HOSTS",
        "127.0.0.1,localhost,testserver",
    ),
    max_request_size_bytes=int(os.getenv("MAX_REQUEST_SIZE_BYTES", str(1024 * 1024))),
    login_rate_limit_count=int(os.getenv("LOGIN_RATE_LIMIT_COUNT", "10")),
    login_rate_limit_window_seconds=int(os.getenv("LOGIN_RATE_LIMIT_WINDOW_SECONDS", "60")),
    account_lockout_threshold=int(os.getenv("ACCOUNT_LOCKOUT_THRESHOLD", "5")),
    account_lockout_minutes=int(os.getenv("ACCOUNT_LOCKOUT_MINUTES", "15")),
    suspicious_login_threshold=int(os.getenv("SUSPICIOUS_LOGIN_THRESHOLD", "8")),
    suspicious_login_window_seconds=int(os.getenv("SUSPICIOUS_LOGIN_WINDOW_SECONDS", "300")),
    enable_audit_log=_bool_env("ENABLE_AUDIT_LOG", True),
    auth_cookie_secure=_bool_env("AUTH_COOKIE_SECURE", False),
    auth_cookie_samesite=os.getenv("AUTH_COOKIE_SAMESITE", "lax").lower(),
    csrf_cookie_name=os.getenv("CSRF_COOKIE_NAME", "propel_csrf"),
    access_cookie_name=os.getenv("ACCESS_COOKIE_NAME", "propel_access"),
    refresh_cookie_name=os.getenv("REFRESH_COOKIE_NAME", "propel_refresh"),
    smtp_host=os.getenv("SMTP_HOST"),
    smtp_port=int(os.getenv("SMTP_PORT", "587")),
    smtp_username=os.getenv("SMTP_USERNAME"),
    smtp_password=os.getenv("SMTP_PASSWORD"),
    smtp_from_email=os.getenv("SMTP_FROM_EMAIL"),
    smtp_use_tls=_bool_env("SMTP_USE_TLS", True),
)
