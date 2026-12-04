import json
import os
from pathlib import Path
import sqlite3

import httpx

from app.config import get_settings

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    get_settings()
    base_url = os.environ.get("NETPULSE_API_URL", "http://127.0.0.1:8001")
    results = {}
    with httpx.Client(base_url=base_url, timeout=15) as client:
        results["health"] = client.get("/health").status_code
        results["missing_token"] = client.get("/devices").status_code
        results["invalid_token"] = client.get("/devices", headers={"Authorization": "Bearer invalid"}).status_code
        profiles = []
        for username, password_key in (("admin", "DEMO_ADMIN_PASSWORD"), ("viewer", "DEMO_VIEWER_PASSWORD")):
            response = client.post("/auth/login", json={"username": username, "password": os.environ[password_key]})
            results[f"{username}_login"] = response.status_code
            assert response.status_code == 200, "Live demo login failed"
            headers = {"Authorization": f"Bearer {response.json()['access_token']}"}
            profile_response = client.get("/auth/me", headers=headers)
            assert profile_response.status_code == 200, "Profile request failed"
            profile = profile_response.json()
            assert "hashed_password" not in profile
            profiles.append({"username": profile["username"], "role": profile["role"], "is_active": profile["is_active"]})
            results[f"{username}_devices"] = client.get("/devices", headers=headers).status_code
            if username == "viewer":
                results["viewer_create"] = client.post("/devices", headers=headers, json={}).status_code
                results["viewer_status_update"] = client.patch("/devices/verification-only/status", headers=headers, json={"status": "offline"}).status_code
        assert results == {
            "health": 200, "missing_token": 401, "invalid_token": 401,
            "admin_login": 200, "admin_devices": 200,
            "viewer_login": 200, "viewer_devices": 200,
            "viewer_create": 403, "viewer_status_update": 403,
        }, "Live HTTP status mismatch"
    with sqlite3.connect(ROOT / "netpulse.db") as current, sqlite3.connect(ROOT / "backups/netpulse-before-security.db") as backup:
        counts = {}
        for table in ("devices", "alerts"):
            before = backup.execute(f"SELECT * FROM {table} ORDER BY 1").fetchall()
            after = current.execute(f"SELECT * FROM {table} ORDER BY 1").fetchall()
            assert before == after, "Original records changed"
            counts[table] = len(after)
        counts["users"] = current.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        assert counts["users"] == 2, "Expected two local demo users"
    report = {"http_results": results, "safe_profiles": profiles, "database_counts": counts, "original_records_unchanged": True}
    (ROOT / "evidence/verification.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()