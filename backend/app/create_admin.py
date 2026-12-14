from __future__ import annotations

from getpass import getpass

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import select

from app.db import get_session_factory
from app.models import ActivityLog, Role, User, UserProfile
from app.security import hash_password


def main() -> None:
    email_input = input("Administrator email: ").strip().lower()
    try:
        email = str(TypeAdapter(EmailStr).validate_python(email_input))
    except ValidationError as error:
        raise SystemExit("Enter a valid email address.") from error

    username = input("Administrator username (3-40 letters, numbers, _, ., -): ").strip()
    password = getpass("Password (at least 12 characters): ")
    confirmation = getpass("Confirm password: ")
    if len(username) < 3 or len(username) > 40:
        raise SystemExit("Username must be 3 to 40 characters.")
    if len(password) < 12 or len(password) > 128:
        raise SystemExit("Password must be 12 to 128 characters.")
    if password != confirmation:
        raise SystemExit("Passwords do not match.")

    factory = get_session_factory()
    with factory.begin() as db:
        if db.scalar(select(User.id).where(User.email == email)):
            raise SystemExit("An account with that email already exists.")
        if db.scalar(select(User.id).where(User.username.ilike(username))):
            raise SystemExit("That username is already in use.")
        if db.get(Role, "admin") is None:
            raise SystemExit("The admin role is missing; run `alembic upgrade head` first.")
        user = User(
            username=username,
            email=email,
            password_hash=hash_password(password),
            role_id="admin",
            profile=UserProfile(),
        )
        db.add(user)
        db.flush()
        db.add(ActivityLog(user_id=user.id, event_type="admin.bootstrap_created", details={}))
    print("Administrator account created.")


if __name__ == "__main__":
    main()
