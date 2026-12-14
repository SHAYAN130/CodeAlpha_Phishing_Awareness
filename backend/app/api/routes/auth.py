from __future__ import annotations

import secrets
import time
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.config import settings
from app.db import get_db
from app.dependencies import get_current_user, require_csrf
from app.models import (
    ActivityLog,
    AuthSession,
    PasswordReset,
    Role,
    User,
    UserProfile,
)
from app.schemas import (
    LoginRequest,
    PasswordChangeRequest,
    PasswordResetConfirm,
    PasswordResetRequest,
    RegisterRequest,
    UserRead,
)
from app.security import create_csrf_token, create_session_token, hash_password, token_digest, verify_password

router = APIRouter(prefix="/auth", tags=["authentication"])
SESSION_COOKIE = "phishaware_session"
CSRF_COOKIE = "phishaware_csrf"
SESSION_HOURS = 12
RESET_MINUTES = 30
_login_attempts: dict[str, list[float]] = {}


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=SESSION_HOURS * 60 * 60,
        path="/",
    )


def _issue_session(db: Session, user: User, response: Response) -> None:
    token = create_session_token()
    db.add(
        AuthSession(
            user_id=user.id,
            token_hash=token_digest(token),
            expires_at=datetime.now(timezone.utc) + timedelta(hours=SESSION_HOURS),
        )
    )
    _set_session_cookie(response, token)


def _check_rate_limit(request: Request, bucket: str, limit: int | None = None) -> None:
    address = request.client.host if request.client else "unknown"
    key = f"{bucket}:{address}"
    now = time.monotonic()
    recent = [
        attempt
        for attempt in _login_attempts.get(key, [])
        if now - attempt < settings.login_rate_window_seconds
    ]
    if len(recent) >= (limit or settings.login_rate_limit):
        raise HTTPException(status_code=429, detail="Too many login attempts. Try again shortly.")
    recent.append(now)
    _login_attempts[key] = recent


@router.get("/csrf")
def issue_csrf_token(response: Response) -> dict[str, str]:
    token = create_csrf_token()
    response.set_cookie(
        CSRF_COOKIE,
        token,
        httponly=False,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=SESSION_HOURS * 60 * 60,
        path="/",
    )
    return {"csrf_token": token}


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_csrf)])
def register(payload: RegisterRequest, response: Response, db: Session = Depends(get_db)) -> UserRead:
    normalized_email = str(payload.email).strip().lower()
    if db.scalar(select(User.id).where(User.email == normalized_email)):
        raise HTTPException(status_code=409, detail="An account with this email already exists.")
    username = payload.username.strip()
    if db.scalar(select(User.id).where(User.username.ilike(username))):
        raise HTTPException(status_code=409, detail="This username is already in use.")

    learner_role = db.get(Role, "learner")
    if learner_role is None:
        learner_role = Role(id="learner", name="Learner")
        db.add(learner_role)
        db.flush()
    user = User(
        username=username,
        email=normalized_email,
        password_hash=hash_password(payload.password),
        role_id=learner_role.id,
        profile=UserProfile(),
    )
    try:
        db.add(user)
        db.flush()
        db.add(ActivityLog(user_id=user.id, event_type="account.registered", details={}))
        _issue_session(db, user, response)
        db.commit()
        db.refresh(user)
    except IntegrityError as error:
        db.rollback()
        raise HTTPException(status_code=409, detail="Email or username is already in use.") from error
    return UserRead(
        id=user.id,
        username=user.username,
        email=user.email,
        role=user.role_id,
        is_active=user.is_active,
        created_at=user.created_at,
    )


@router.post("/login", response_model=UserRead, dependencies=[Depends(require_csrf)])
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
) -> UserRead:
    _check_rate_limit(request, "login")
    user = db.scalar(
        select(User)
        .options(joinedload(User.role))
        .where(User.email == str(payload.email).strip().lower())
    )
    if user is None or not user.is_active or not verify_password(user.password_hash, payload.password):
        raise HTTPException(status_code=401, detail="Invalid email or password.")
    _issue_session(db, user, response)
    db.add(ActivityLog(user_id=user.id, event_type="auth.login", details={}))
    db.commit()
    return UserRead(
        id=user.id,
        username=user.username,
        email=user.email,
        role=user.role_id,
        is_active=user.is_active,
        created_at=user.created_at,
    )


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_csrf)])
def logout(
    request: Request,
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    response.delete_cookie(SESSION_COOKIE, httponly=True, secure=settings.cookie_secure, samesite="lax", path="/")
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        db.query(AuthSession).filter(
            AuthSession.user_id == user.id,
            AuthSession.token_hash == token_digest(token),
        ).delete(synchronize_session=False)
    db.add(ActivityLog(user_id=user.id, event_type="auth.logout", details={}))
    db.commit()
    response.status_code = status.HTTP_204_NO_CONTENT
    return response


@router.get("/me", response_model=UserRead)
def current_user(user: User = Depends(get_current_user)) -> UserRead:
    return UserRead(
        id=user.id,
        username=user.username,
        email=user.email,
        role=user.role_id,
        is_active=user.is_active,
        created_at=user.created_at,
    )


@router.get("/sessions")
def list_sessions(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> list[dict[str, object]]:
    sessions = db.scalars(
        select(AuthSession)
        .where(AuthSession.user_id == user.id)
        .order_by(AuthSession.created_at.desc())
    ).all()
    return [
        {"id": item.id, "created_at": item.created_at, "expires_at": item.expires_at}
        for item in sessions
    ]


@router.delete("/sessions/{session_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_csrf)])
def revoke_session(
    session_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    session = db.scalar(
        select(AuthSession).where(AuthSession.id == session_id, AuthSession.user_id == user.id)
    )
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    db.delete(session)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/forgot-password", dependencies=[Depends(require_csrf)])
def forgot_password(
    payload: PasswordResetRequest,
    request: Request,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    _check_rate_limit(request, "password-reset", limit=3)
    if settings.production:
        raise HTTPException(status_code=503, detail="Password reset email delivery is not configured.")
    user = db.scalar(select(User).where(User.email == str(payload.email).strip().lower()))
    response = {"message": "If the account exists, password reset instructions will be provided."}
    if user is None:
        if not settings.production:
            response["development_reset_token"] = secrets.token_urlsafe(36)
        return response
    token = secrets.token_urlsafe(36)
    db.add(
        PasswordReset(
            user_id=user.id,
            token_hash=token_digest(token),
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=RESET_MINUTES),
        )
    )
    db.commit()
    response["development_reset_token"] = token
    return response


@router.post("/reset-password", dependencies=[Depends(require_csrf)])
def reset_password(
    payload: PasswordResetConfirm,
    response: Response,
    db: Session = Depends(get_db),
) -> dict[str, str]:
    reset = db.scalar(
        select(PasswordReset).where(PasswordReset.token_hash == token_digest(payload.token), PasswordReset.used_at.is_(None))
    )
    if reset is None:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token.")
    expires_at = reset.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= datetime.now(timezone.utc):
        raise HTTPException(status_code=400, detail="Invalid or expired reset token.")
    user = db.get(User, reset.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=400, detail="Invalid or expired reset token.")
    user.password_hash = hash_password(payload.new_password)
    reset.used_at = datetime.now(timezone.utc)
    db.query(AuthSession).filter(AuthSession.user_id == user.id).delete(synchronize_session=False)
    response.delete_cookie(SESSION_COOKIE, httponly=True, secure=settings.cookie_secure, samesite="lax", path="/")
    db.add(ActivityLog(user_id=user.id, event_type="auth.password_reset", details={}))
    db.commit()
    return {"message": "Password reset successfully. Sign in with your new password."}


@router.post("/change-password", dependencies=[Depends(require_csrf)])
def change_password(
    payload: PasswordChangeRequest,
    response: Response,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    if not verify_password(user.password_hash, payload.current_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect.")
    user.password_hash = hash_password(payload.new_password)
    db.query(AuthSession).filter(AuthSession.user_id == user.id).delete(synchronize_session=False)
    response.delete_cookie(SESSION_COOKIE, httponly=True, secure=settings.cookie_secure, samesite="lax", path="/")
    db.add(ActivityLog(user_id=user.id, event_type="auth.password_changed", details={}))
    db.commit()
    return {"message": "Password changed. Sign in again on your devices."}
