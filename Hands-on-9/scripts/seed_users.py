import os

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db.database import Base, create_database
from app.db.models import UserRow
from app.security import hash_password


def seed_users(session: Session, admin_password: str, viewer_password: str) -> dict[str, int]:
    if min(len(admin_password), len(viewer_password)) < 12:
        raise ValueError("Set both demo passwords locally to at least 12 characters")
    if admin_password == viewer_password:
        raise ValueError("Use different demo passwords")
    created = 0
    skipped = 0
    for username, role, password in (("admin", "admin", admin_password), ("viewer", "viewer", viewer_password)):
        existing = session.scalar(select(UserRow).where(UserRow.username == username))
        if existing is not None:
            skipped += 1
            continue
        session.add(UserRow(username=username, hashed_password=hash_password(password), role=role, is_active=True))
        session.flush()
        created += 1
    return {"created": created, "skipped": skipped}


def main() -> None:
    get_settings()
    engine, session_factory = create_database(os.environ.get("DATABASE_URL", "sqlite:///./netpulse.db"))
    try:
        Base.metadata.create_all(engine)
        with session_factory.begin() as session:
            result = seed_users(session, os.environ.get("DEMO_ADMIN_PASSWORD", ""), os.environ.get("DEMO_VIEWER_PASSWORD", ""))
        print(f"Demo users: created={result['created']}, skipped={result['skipped']}. No existing users changed.")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()