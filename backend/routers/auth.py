from datetime import datetime, timedelta, timezone

import logging
import secrets

from fastapi import APIRouter, Body, Depends, HTTPException, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from config import settings
from db import get_db
from deps import get_current_user
from models import LoginAttempt, RefreshToken, School, User, UserRole
from schemas import LoginRequest, RefreshRequest, TokenResponse, UserCreate, UserOut
from security import (
    create_access_token,
    create_refresh_token,
    decode_access_token,
    hash_password,
    verify_password,
)


router = APIRouter(prefix="/auth", tags=["auth"])
logger = logging.getLogger(__name__)


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _normalize_username(value: str) -> str:
    return value.strip().lower()


def _normalize_email(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip().lower()
    return cleaned or None


def _get_request_ip(request: Request) -> str:
    forwarded_for = request.headers.get("X-Forwarded-For", "").strip()
    if forwarded_for:
        first_hop = forwarded_for.split(",")[0].strip()
        if first_hop:
            return first_hop
    return request.client.host if request.client else "unknown"


def _count_recent_failures(
    db: Session,
    *,
    source_ip: str,
    identifier: str,
    within_seconds: int,
) -> int:
    cutoff_dt = datetime.now(timezone.utc) - timedelta(seconds=within_seconds)
    return int(
        db.scalar(
            select(func.count(LoginAttempt.id)).where(
                LoginAttempt.source_ip == source_ip,
                LoginAttempt.username_identifier == identifier,
                LoginAttempt.was_successful.is_(False),
                LoginAttempt.attempted_at >= cutoff_dt,
            )
        )
        or 0
    )


def _count_recent_ip_failures(db: Session, *, source_ip: str, within_seconds: int) -> int:
    cutoff_dt = datetime.now(timezone.utc) - timedelta(seconds=within_seconds)
    return int(
        db.scalar(
            select(func.count(LoginAttempt.id)).where(
                LoginAttempt.source_ip == source_ip,
                LoginAttempt.was_successful.is_(False),
                LoginAttempt.attempted_at >= cutoff_dt,
            )
        )
        or 0
    )


def _record_login_attempt(
    db: Session,
    *,
    identifier: str,
    source_ip: str,
    was_successful: bool,
    user: User | None = None,
    failure_reason: str | None = None,
) -> LoginAttempt:
    recent_ip_failures = _count_recent_ip_failures(
        db,
        source_ip=source_ip,
        within_seconds=settings.suspicious_login_window_seconds,
    )
    is_suspicious = (
        not was_successful
        and recent_ip_failures + 1 >= settings.suspicious_login_threshold
    )
    attempt = LoginAttempt(
        user_id=user.id if user else None,
        username_identifier=identifier,
        source_ip=source_ip,
        was_successful=was_successful,
        failure_reason=failure_reason,
        is_suspicious=is_suspicious,
    )
    db.add(attempt)
    db.flush()
    if is_suspicious:
        logger.warning("Suspicious login activity detected for %s from %s", identifier, source_ip)
    return attempt


def _register_failed_login(
    db: Session,
    *,
    user: User | None,
    identifier: str,
    source_ip: str,
    failure_reason: str,
) -> None:
    now = datetime.now(timezone.utc)
    _record_login_attempt(
        db,
        identifier=identifier,
        source_ip=source_ip,
        was_successful=False,
        user=user,
        failure_reason=failure_reason,
    )
    if user:
        user.last_failed_login_at = now
        if failure_reason == "INVALID_CREDENTIALS":
            user.failed_login_count += 1
            if user.failed_login_count >= settings.account_lockout_threshold:
                user.locked_until = now + timedelta(minutes=settings.account_lockout_minutes)
    db.commit()


def _set_session_cookies(response: Response, *, access_token: str, refresh_token: str) -> str:
    csrf_token = secrets.token_urlsafe(32)
    same_site = settings.auth_cookie_samesite
    response.set_cookie(
        key=settings.access_cookie_name,
        value=access_token,
        httponly=True,
        secure=settings.auth_cookie_secure,
        samesite=same_site,
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
    )
    response.set_cookie(
        key=settings.refresh_cookie_name,
        value=refresh_token,
        httponly=True,
        secure=settings.auth_cookie_secure,
        samesite=same_site,
        max_age=settings.refresh_token_expire_minutes * 60,
        path="/",
    )
    response.set_cookie(
        key=settings.csrf_cookie_name,
        value=csrf_token,
        httponly=False,
        secure=settings.auth_cookie_secure,
        samesite=same_site,
        max_age=settings.refresh_token_expire_minutes * 60,
        path="/",
    )
    return csrf_token


def _clear_session_cookies(response: Response) -> None:
    for cookie_name in (
        settings.access_cookie_name,
        settings.refresh_cookie_name,
        settings.csrf_cookie_name,
    ):
        response.delete_cookie(cookie_name, path="/", samesite=settings.auth_cookie_samesite)


def _extract_refresh_token(request: Request, payload: "RefreshRequest | None") -> str:
    if payload and payload.refresh_token:
        return payload.refresh_token
    cookie_token = request.cookies.get(settings.refresh_cookie_name)
    if cookie_token:
        return cookie_token
    raise HTTPException(status_code=401, detail="Missing refresh token")


@router.post("/bootstrap-manager", response_model=UserOut)
def bootstrap_manager(payload: UserCreate, db: Session = Depends(get_db)) -> User:
    if not settings.allow_bootstrap_manager:
        raise HTTPException(status_code=403, detail="Bootstrap is disabled")
    school = db.scalar(select(School).order_by(School.id.asc()))
    if not school:
        school = School(name="Default School")
        db.add(school)
        db.flush()
    manager_exists = db.scalar(
        select(User.id).where(User.role == UserRole.MANAGER, User.school_id == school.id)
    )
    if manager_exists:
        raise HTTPException(status_code=400, detail="Manager already exists")
    if payload.role != UserRole.MANAGER:
        raise HTTPException(status_code=400, detail="Bootstrap must create MANAGER role")

    normalized_username = _normalize_username(payload.username)
    normalized_email = _normalize_email(payload.email)
    if db.scalar(
        select(User.id).where(
            User.school_id == school.id,
            User.username == normalized_username,
        )
    ):
        raise HTTPException(status_code=400, detail="Username already exists for this school")
    if normalized_email and db.scalar(
        select(User.id).where(
            User.school_id == school.id,
            User.email == normalized_email,
        )
    ):
        raise HTTPException(status_code=400, detail="Email already exists")
    user = User(
        school_id=school.id,
        full_name=payload.full_name,
        username=normalized_username,
        email=normalized_email,
        password_hash=hash_password(payload.password),
        role=payload.role,
        is_active=payload.is_active,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> TokenResponse:
    identifier = _normalize_username(payload.username or payload.email or "")
    source_ip = _get_request_ip(request)
    recent_failures = _count_recent_failures(
        db,
        source_ip=source_ip,
        identifier=identifier,
        within_seconds=settings.login_rate_limit_window_seconds,
    )
    if recent_failures >= settings.login_rate_limit_count:
        _record_login_attempt(
            db,
            identifier=identifier,
            source_ip=source_ip,
            was_successful=False,
            failure_reason="RATE_LIMITED",
        )
        db.commit()
        raise HTTPException(status_code=429, detail="Too many login attempts, try again later")

    # Username-first identity activation: keep one-release email fallback for safe rollout.
    user = db.scalar(select(User).where(User.username == identifier))
    if not user:
        user = db.scalar(select(User).where(User.email == identifier))
    if user and user.locked_until and _as_utc(user.locked_until) > datetime.now(timezone.utc):
        _register_failed_login(
            db,
            user=user,
            identifier=identifier,
            source_ip=source_ip,
            failure_reason="ACCOUNT_LOCKED",
        )
        raise HTTPException(status_code=423, detail="Account temporarily locked due to repeated failed sign-ins")
    if not user or not verify_password(payload.password, user.password_hash):
        _register_failed_login(
            db,
            user=user,
            identifier=identifier,
            source_ip=source_ip,
            failure_reason="INVALID_CREDENTIALS",
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password",
        )
    if not user.is_active:
        _register_failed_login(
            db,
            user=user,
            identifier=identifier,
            source_ip=source_ip,
            failure_reason="INACTIVE_USER",
        )
        raise HTTPException(status_code=403, detail="User is inactive")

    _record_login_attempt(
        db,
        identifier=identifier,
        source_ip=source_ip,
        was_successful=True,
        user=user,
    )
    user.failed_login_count = 0
    user.locked_until = None
    user.last_failed_login_at = None
    user.last_login_at = datetime.now(timezone.utc)
    access_token = create_access_token(user.id, user.role, user.token_version)
    refresh_token, jti, expires_at = create_refresh_token(user.id, user.role, user.token_version)
    db.add(RefreshToken(user_id=user.id, jti=jti, expires_at=expires_at))
    db.commit()
    _set_session_cookies(response, access_token=access_token, refresh_token=refresh_token)
    return TokenResponse(access_token=access_token, refresh_token=refresh_token)


@router.post("/refresh", response_model=TokenResponse)
def refresh(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = Body(default=None),
    db: Session = Depends(get_db),
) -> TokenResponse:
    refresh_token = _extract_refresh_token(request, payload)
    try:
        token_payload = decode_access_token(refresh_token)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=401, detail="Invalid refresh token") from exc
    if token_payload.get("type") != "refresh":
        raise HTTPException(status_code=401, detail="Invalid refresh token type")

    jti = token_payload.get("jti")
    user_id = int(token_payload.get("sub", "0"))
    token_version = int(token_payload.get("ver", "-1"))
    if not jti or user_id <= 0:
        raise HTTPException(status_code=401, detail="Invalid refresh token payload")

    token_record = db.scalar(select(RefreshToken).where(RefreshToken.jti == jti))
    if not token_record:
        raise HTTPException(status_code=401, detail="Unknown refresh token")
    if token_record.revoked_at is not None:
        raise HTTPException(status_code=401, detail="Refresh token revoked")
    if _as_utc(token_record.expires_at) <= datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="Refresh token expired")

    user = db.get(User, user_id)
    if not user or not user.is_active or token_version != user.token_version:
        raise HTTPException(status_code=401, detail="User is not active")

    token_record.revoked_at = datetime.now(timezone.utc)
    access_token = create_access_token(user.id, user.role, user.token_version)
    new_refresh, new_jti, new_expires_at = create_refresh_token(user.id, user.role, user.token_version)
    db.add(RefreshToken(user_id=user.id, jti=new_jti, expires_at=new_expires_at))
    db.commit()
    _set_session_cookies(response, access_token=access_token, refresh_token=new_refresh)
    return TokenResponse(access_token=access_token, refresh_token=new_refresh)


@router.post("/logout", status_code=204)
def logout(
    request: Request,
    response: Response,
    payload: RefreshRequest | None = Body(default=None),
    db: Session = Depends(get_db),
) -> None:
    try:
        refresh_token = _extract_refresh_token(request, payload)
        token_payload = decode_access_token(refresh_token)
        jti = token_payload.get("jti")
    except Exception:  # noqa: BLE001
        _clear_session_cookies(response)
        return
    if not jti:
        _clear_session_cookies(response)
        return
    token_record = db.scalar(select(RefreshToken).where(RefreshToken.jti == jti))
    if token_record and token_record.revoked_at is None:
        token_record.revoked_at = datetime.now(timezone.utc)
        db.commit()
    _clear_session_cookies(response)


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)) -> User:
    return current_user
