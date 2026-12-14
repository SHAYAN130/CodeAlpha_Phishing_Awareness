from __future__ import annotations

import hmac
from collections.abc import Callable
from datetime import datetime, timezone

from fastapi import Depends, Header, HTTPException, Request, Security, status
from fastapi.security import APIKeyCookie
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.db import get_db
from app.models import AuthSession, User
from app.security import token_digest, verify_csrf_token

session_cookie_scheme = APIKeyCookie(name="phishaware_session", auto_error=False)


def require_csrf(
    request: Request,
    csrf_header: str | None = Header(default=None, alias="X-CSRF-Token"),
) -> None:
    cookie = request.cookies.get("phishaware_csrf")
    if (
        not cookie
        or not csrf_header
        or not hmac.compare_digest(cookie, csrf_header)
        or not verify_csrf_token(cookie)
    ):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid or missing CSRF token.")


def get_current_user(
    request: Request,
    db: Session = Depends(get_db),
    session_token: str | None = Security(session_cookie_scheme),
) -> User:
    token = session_token or request.cookies.get("phishaware_session")
    return _get_user_from_token(token, db)


def _get_user_from_token(token: str | None, db: Session) -> User:
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
    auth_session = db.scalar(
        select(AuthSession)
        .options(joinedload(AuthSession.user).joinedload(User.role))
        .where(AuthSession.token_hash == token_digest(token))
    )
    if auth_session is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
    expires_at = auth_session.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= datetime.now(timezone.utc) or not auth_session.user.is_active:
        db.delete(auth_session)
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session has expired.")
    return auth_session.user


def get_optional_current_user(
    request: Request,
    db: Session = Depends(get_db),
) -> User | None:
    token = request.cookies.get("phishaware_session")
    if not token:
        return None
    try:
        return _get_user_from_token(token, db)
    except HTTPException as error:
        if error.status_code == status.HTTP_401_UNAUTHORIZED:
            return None
        raise


def require_role(*allowed_roles: str) -> Callable[..., User]:
    def role_dependency(user: User = Depends(get_current_user)) -> User:
        if user.role_id not in allowed_roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions.")
        return user

    return role_dependency
