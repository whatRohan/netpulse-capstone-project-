import pytest
import os
import secrets
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.db.database import create_database, get_session
from app.main import create_app
from app.db.models import UserRow
from app.security import create_access_token, hash_password

os.environ["JWT_SECRET_KEY"] = secrets.token_urlsafe(48)
os.environ["CORS_ORIGINS"] = "http://localhost:5173,http://127.0.0.1:5173"
TEST_PASSWORD = secrets.token_urlsafe(24)
TEST_HASH = hash_password(TEST_PASSWORD)


@pytest.fixture
def client(tmp_path):
    database_path = tmp_path / "test_netpulse.db"
    engine, session_factory = create_database(f"sqlite:///{database_path}")
    application = create_app(f"sqlite:///{database_path}")

    def override_get_session():
        session: Session = session_factory()
        try:
            yield session
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    application.dependency_overrides[get_session] = override_get_session
    with TestClient(application, raise_server_exceptions=False) as test_client:
        with session_factory() as session:
            session.add_all([
                UserRow(username="admin", hashed_password=TEST_HASH, role="admin"),
                UserRow(username="viewer", hashed_password=TEST_HASH, role="viewer"),
            ])
            session.commit()
        token = create_access_token("admin", application.state.settings)
        test_client.headers["Authorization"] = f"Bearer {token}"
        yield test_client
    application.dependency_overrides.clear()
    engine.dispose()
