from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from app.extensions import db
from app.models import User
from app.services.errors import ConflictError

# Checked when the email is unknown, so that both cases take about the same time.
_DUMMY_HASH = generate_password_hash("no-such-user")


def normalize_email(email: str) -> str:
    return email.strip().lower()


def get_by_email(email: str) -> User | None:
    return db.session.scalar(select(User).where(User.email == normalize_email(email)))


def register(email: str, name: str, password: str, *, is_admin: bool = False) -> User:
    user = User(email=normalize_email(email), name=name.strip(), is_admin=is_admin)
    user.set_password(password)
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError as exc:
        db.session.rollback()
        raise ConflictError("This email is already registered.") from exc
    return user


def authenticate(email: str, password: str) -> User | None:
    user = get_by_email(email)
    if user is None:
        check_password_hash(_DUMMY_HASH, password)
        return None
    return user if user.check_password(password) else None


def count() -> int:
    return db.session.scalar(select(func.count()).select_from(User)) or 0
