from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.dependencies import get_current_user, require_csrf
from app.db import get_db
from app.models import ActivityLog, User, UserProfile
from app.schemas import ActivityRead, ProfileRead, ProfileUpdate, UserRead, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])


def _read_user(user: User) -> UserRead:
    return UserRead(
        id=user.id,
        username=user.username,
        email=user.email,
        role=user.role_id,
        is_active=user.is_active,
        created_at=user.created_at,
    )


@router.get("/me", response_model=UserRead)
def get_my_account(user: User = Depends(get_current_user)) -> UserRead:
    return _read_user(user)


@router.put("/me", response_model=UserRead, dependencies=[Depends(require_csrf)])
def update_my_account(
    payload: UserUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserRead:
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    if "username" in changes:
        changes["username"] = changes["username"].strip()
        conflict = db.scalar(
            select(User.id).where(User.username.ilike(changes["username"]), User.id != user.id)
        )
        if conflict:
            raise HTTPException(status_code=409, detail="This username is already in use.")
    if "email" in changes:
        changes["email"] = str(changes["email"]).strip().lower()
        conflict = db.scalar(select(User.id).where(User.email == changes["email"], User.id != user.id))
        if conflict:
            raise HTTPException(status_code=409, detail="An account with this email already exists.")
    for key, value in changes.items():
        setattr(user, key, value)
    db.add(ActivityLog(user_id=user.id, event_type="account.updated", details={"fields": sorted(changes)}))
    db.commit()
    db.refresh(user)
    return _read_user(user)


@router.get("/me/profile", response_model=ProfileRead)
def get_my_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> ProfileRead:
    profile = db.get(UserProfile, user.id)
    if profile is None:
        profile = UserProfile(user_id=user.id)
        db.add(profile)
        db.commit()
        db.refresh(profile)
    return ProfileRead(display_name=profile.display_name, organization=profile.organization)


@router.put("/me/profile", response_model=ProfileRead, dependencies=[Depends(require_csrf)])
def update_my_profile(
    payload: ProfileUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProfileRead:
    profile = db.get(UserProfile, user.id)
    if profile is None:
        profile = UserProfile(user_id=user.id)
        db.add(profile)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, key, value)
    db.add(ActivityLog(user_id=user.id, event_type="profile.updated", details={}))
    db.commit()
    db.refresh(profile)
    return ProfileRead(display_name=profile.display_name, organization=profile.organization)


@router.get("/me/activity", response_model=list[ActivityRead])
def my_activity(
    limit: int = 20,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ActivityRead]:
    entries = db.scalars(
        select(ActivityLog)
        .where(ActivityLog.user_id == user.id)
        .order_by(ActivityLog.created_at.desc())
        .limit(min(max(limit, 1), 100))
    ).all()
    return [ActivityRead(event_type=row.event_type, details=row.details, created_at=row.created_at) for row in entries]
