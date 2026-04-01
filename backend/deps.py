from collections.abc import Callable

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from config import settings
from db import get_db
from models import User, UserRole
from security import decode_access_token


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)


def get_current_user(
    request: Request,
    bearer_token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid authentication credentials",
    )
    try:
        token = bearer_token or request.cookies.get(settings.access_cookie_name)
        if not token:
            raise credentials_error
        payload = decode_access_token(token)
        if payload.get("type") != "access":
            raise credentials_error
        user_id = int(payload.get("sub", "0"))
        token_version = int(payload.get("ver", "-1"))
    except Exception as exc:  # noqa: BLE001
        raise credentials_error from exc

    user = db.get(User, user_id)
    if not user or not user.is_active or not user.school_id or token_version != user.token_version:
        raise credentials_error
    return user


def require_roles(*roles: UserRole) -> Callable:
    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return user

    return dependency
