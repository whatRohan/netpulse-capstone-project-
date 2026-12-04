from datetime import datetime, timedelta, timezone

import jwt
import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db.models import UserRow
from app.security import create_access_token, hash_password, verify_password
from conftest import TEST_PASSWORD
from scripts.seed_users import seed_users


def as_user(client, username):
    token = create_access_token(username, client.app.state.settings)
    client.headers["Authorization"] = f"Bearer {token}"


def test_login_and_safe_profile(client):
    response = client.post("/auth/login", json={"username": "admin", "password": TEST_PASSWORD})
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    token = response.json()["access_token"]
    profile = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert profile.status_code == 200
    assert profile.json()["role"] == "admin"
    assert "password" not in profile.text
    assert "hashed_password" not in profile.json()


@pytest.mark.parametrize("username", ["admin", "unknown"])
def test_invalid_login_is_generic(client, username):
    response = client.post("/auth/login", json={"username": username, "password": "wrong"})
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.json() == {"detail": "Invalid credentials or access token"}


@pytest.mark.parametrize("path", ["/devices", "/alerts", "/analytics/devices", "/devices/summary", "/auth/me", "/devices/missing", "/devices/missing/probe"])
def test_missing_token_denied(client, path):
    client.headers.pop("Authorization")
    assert client.get(path).status_code == 401


@pytest.mark.parametrize("variant", ["expired", "tampered", "missing_sub", "missing_iat", "missing_exp", "algorithm", "future_iat", "empty_sub"])
def test_invalid_tokens(client, variant):
    settings = client.app.state.settings
    now = datetime.now(timezone.utc)
    claims = {"sub": "admin", "iat": now, "exp": now + timedelta(minutes=5)}
    if variant == "expired":
        claims["iat"] = now - timedelta(minutes=10)
        claims["exp"] = now - timedelta(minutes=1)
    if variant.startswith("missing_"):
        claims.pop(variant.removeprefix("missing_"))
    if variant == "future_iat":
        claims["iat"] = now + timedelta(minutes=3)
    if variant == "empty_sub":
        claims["sub"] = ""
    token = jwt.encode(claims, settings.secret if variant != "tampered" else "x" * 48,
                       algorithm="HS384" if variant == "algorithm" else "HS256")
    assert client.get("/devices", headers={"Authorization": f"Bearer {token}"}).status_code == 401


@pytest.mark.parametrize("operation", ["inactive", "deleted", "demoted"])
def test_current_database_permissions(client, operation):
    with client.app.state.session_factory() as session:
        user = session.scalar(select(UserRow).where(UserRow.username == "admin"))
        if operation == "deleted":
            session.delete(user)
        elif operation == "inactive":
            user.is_active = False
        else:
            user.role = "viewer"
        session.commit()
    if operation == "demoted":
        assert client.get("/devices").status_code == 200
        assert client.post("/devices", json={}).status_code == 403
    else:
        assert client.get("/devices").status_code == 401


def test_viewer_reads_and_write_denials(client):
    as_user(client, "viewer")
    for path in ("/devices", "/alerts", "/analytics/devices", "/devices/summary"):
        assert client.get(path).status_code == 200
    assert client.post("/devices", json={}).status_code == 403
    assert client.patch("/devices/anything/status", json={"status": "offline"}).status_code == 403


def test_admin_write_and_read_only_probe(client):
    data = {"device_id": "SEC-1", "name": "Security Router", "device_type": "router", "ip_address": "10.0.0.1"}
    assert client.post("/devices", json=data).status_code == 201
    assert client.patch("/devices/SEC-1/status", json={"status": "offline"}).status_code == 200
    before = client.get("/alerts").json()
    as_user(client, "viewer")
    assert client.get("/devices/SEC-1/probe").status_code == 200
    assert client.get("/devices/SEC-1").json()["status"] == "offline"
    assert client.get("/alerts").json() == before


def test_hashing_and_malformed_hash():
    hashed = hash_password(TEST_PASSWORD)
    assert hashed.startswith("$argon2id$")
    assert verify_password(TEST_PASSWORD, hashed)
    assert not verify_password("wrong", hashed)
    assert not verify_password(TEST_PASSWORD, "broken")
    assert not verify_password(TEST_PASSWORD, None)


def test_user_uniqueness_and_role_constraint(client):
    for username, role in [("admin", "viewer"), ("other", "root")]:
        with client.app.state.session_factory() as session:
            session.add(UserRow(username=username, hashed_password="unused", role=role))
            with pytest.raises(IntegrityError):
                session.commit()
            session.rollback()


def test_validation_never_echoes_credentials(client, capfd):
    sentinel = "PRIVATE-DO-NOT-EXPOSE-" * 100
    response = client.post("/auth/login", json={"username": "admin", "password": sentinel})
    assert response.status_code == 422
    assert sentinel not in response.text
    assert sentinel not in capfd.readouterr().out


def test_security_headers_and_cors(client):
    for path in ("/health", "/devices", "/docs", "/nonexistent"):
        response = client.get(path)
        assert response.headers["x-content-type-options"] == "nosniff"
        assert response.headers["x-frame-options"] == "DENY"
        assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"
    for origin in ("http://localhost:5173", "http://127.0.0.1:5173"):
        response = client.options("/devices", headers={"Origin": origin, "Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "authorization,content-type"})
        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == origin
    response = client.options("/devices", headers={"Origin": "https://untrusted.example", "Access-Control-Request-Method": "POST"})
    assert response.status_code == 400
    assert "access-control-allow-origin" not in response.headers


def test_inactive_and_broken_hash_login(client):
    with client.app.state.session_factory() as session:
        user = session.scalar(select(UserRow).where(UserRow.username == "admin"))
        user.hashed_password = "invalid-hash"
        session.commit()
    assert client.post("/auth/login", json={"username": "admin", "password": TEST_PASSWORD}).status_code == 401
    with client.app.state.session_factory() as session:
        user = session.scalar(select(UserRow).where(UserRow.username == "viewer"))
        user.is_active = False
        session.commit()
    assert client.post("/auth/login", json={"username": "viewer", "password": TEST_PASSWORD}).status_code == 401


def test_seed_idempotency_and_no_overwrite(client):
    with client.app.state.session_factory.begin() as session:
        for user in session.scalars(select(UserRow)).all():
            session.delete(user)
        session.flush()
        assert seed_users(session, TEST_PASSWORD, TEST_PASSWORD + "viewer") == {"created": 2, "skipped": 0}
        first = {user.username: (user.id, user.role, user.hashed_password) for user in session.scalars(select(UserRow))}
        assert seed_users(session, TEST_PASSWORD + "changed", TEST_PASSWORD + "different") == {"created": 0, "skipped": 2}
        second = {user.username: (user.id, user.role, user.hashed_password) for user in session.scalars(select(UserRow))}
        assert first == second


@pytest.mark.parametrize("passwords", [("", ""), ("short", "a-longer-password"), ("same-password-123", "same-password-123")])
def test_seed_password_requirements(client, passwords):
    with client.app.state.session_factory.begin() as session:
        with pytest.raises(ValueError):
            seed_users(session, *passwords)


def test_sql_search_is_parameterized(client):
    data = {"device_id": "SAFE-1", "name": "Safe Router", "device_type": "router", "ip_address": "10.0.0.2"}
    assert client.post("/devices", json=data).status_code == 201
    assert client.get("/devices", params={"search": "' OR 1=1 --"}).json() == []
    assert len(client.get("/devices").json()) == 1


def test_safe_server_error_has_security_headers(client):
    from app.routes.devices import get_device_service

    def fail_service():
        raise RuntimeError("private-value")

    client.app.dependency_overrides[get_device_service] = fail_service
    response = client.get("/devices")
    assert response.status_code == 500
    assert response.json() == {"detail": "Internal server error"}
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"