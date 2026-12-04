import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")


@dataclass(frozen=True)
class Settings:
    secret: str
    algorithm: str = "HS256"
    token_minutes: int = 30
    origins: tuple[str, ...] = ("http://localhost:5173", "http://127.0.0.1:5173")


def get_settings() -> Settings:
    secret = os.environ.get("JWT_SECRET_KEY", "")
    if len(secret) < 32 or secret.startswith("REPLACE_"):
        raise RuntimeError("Set JWT_SECRET_KEY to a strong random secret in the local .env")
    origins = tuple(origin.strip() for origin in os.environ.get(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",") if origin.strip())
    if not origins or "*" in origins:
        raise RuntimeError("CORS_ORIGINS must list explicit frontend origins")
    return Settings(secret=secret, origins=origins)