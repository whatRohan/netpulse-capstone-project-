import argparse
import getpass
import os
from pathlib import Path
import secrets

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description="Create private local NetPulse configuration")
    parser.add_argument("--generate-demo-passwords", action="store_true", help="Generate local-only random demo passwords without printing them")
    arguments = parser.parse_args()
    env_path = ROOT / ".env"
    if env_path.exists():
        values = dotenv_values(env_path)
        if all(values.get(key) for key in ("JWT_SECRET_KEY", "DEMO_ADMIN_PASSWORD", "DEMO_VIEWER_PASSWORD")):
            print("Local .env already exists; nothing changed.")
            return
        raise SystemExit("Existing .env is incomplete. Set missing values locally; it was not overwritten.")
    if arguments.generate_demo_passwords:
        admin_password = secrets.token_urlsafe(24)
        viewer_password = secrets.token_urlsafe(24)
    else:
        admin_password = getpass.getpass("Set admin password (at least 12 characters): ")
        viewer_password = getpass.getpass("Set viewer password (at least 12 characters): ")
    if min(len(admin_password), len(viewer_password)) < 12 or admin_password == viewer_password:
        raise SystemExit("Use different passwords, each at least 12 characters long.")
    if any(character in admin_password + viewer_password for character in "\r\n"):
        raise SystemExit("Passwords must not contain newlines.")
    def quoted(value: str) -> str:
        return "'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'"
    descriptor = os.open(env_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(descriptor, "w") as stream:
        stream.write(f"JWT_SECRET_KEY={secrets.token_urlsafe(48)}\n")
        stream.write("CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173\n")
        stream.write("DATABASE_URL=sqlite:///./netpulse.db\n")
        stream.write(f"DEMO_ADMIN_PASSWORD={quoted(admin_password)}\n")
        stream.write(f"DEMO_VIEWER_PASSWORD={quoted(viewer_password)}\n")
    print("Created private local .env (mode 600). Passwords and signing secret were not printed.")
    print("View credentials only in your local editor. Never publish or screenshot .env.")


if __name__ == "__main__":
    main()