import argparse
from datetime import datetime, timezone
from pathlib import Path
import sqlite3
import sys
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db.database import create_database
from app.db.models import AlertRow, DeviceRow

DEMO_ALERTS = (
    ("Cisco-Core-Router-01", "[NETPULSE_DEMO_HO7] Core router connectivity interrupted"),
    ("Cisco-Core-Router-01", "[NETPULSE_DEMO_HO7] Core router connectivity restored"),
    ("Cisco-Edge-Switch-01", "[NETPULSE_DEMO_HO7] Edge switch link changed"),
    ("App-Server-01", "[NETPULSE_DEMO_HO7] Application server health warning"),
)
DEMO_MESSAGES = tuple(message for _, message in DEMO_ALERTS)


def backup_database(database_path: Path) -> Path:
    if not database_path.is_file():
        raise FileNotFoundError(f"Database not found: {database_path}")
    backup_dir = database_path.parent / "backups"
    backup_dir.mkdir(exist_ok=True)
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    backup_path = backup_dir / f"netpulse-before-alert-demo-{timestamp}-{uuid4().hex[:8]}.db"
    with sqlite3.connect(f"file:{database_path}?mode=ro", uri=True) as source, sqlite3.connect(backup_path) as backup:
        source.backup(backup)
    return backup_path


def seed_alerts(session: Session) -> tuple[list[int], int]:
    devices = {row.name: row.device_id for row in session.scalars(select(DeviceRow).where(DeviceRow.name.in_([name for name, _ in DEMO_ALERTS])))}
    missing = sorted({name for name, _ in DEMO_ALERTS} - devices.keys())
    if missing:
        raise ValueError(f"Missing demo devices: {', '.join(missing)}; run scripts/seed_devices.py first")
    inserted: list[int] = []
    skipped = 0
    for name, message in DEMO_ALERTS:
        existing = session.scalar(select(AlertRow).where(AlertRow.message == message))
        if existing is not None:
            skipped += 1
            continue
        alert = AlertRow(device_id=devices[name], message=message)
        session.add(alert)
        session.flush()
        inserted.append(alert.id)
    return inserted, skipped


def cleanup_alerts(session: Session) -> int:
    result = session.execute(delete(AlertRow).where(AlertRow.message.in_(DEMO_MESSAGES)))
    return result.rowcount


def main() -> None:
    parser = argparse.ArgumentParser(description="Back up SQLite and add or remove marked Hands-on 7 demo alerts.")
    parser.add_argument("--cleanup", action="store_true", help="Remove only Hands-on 7 demo alerts")
    args = parser.parse_args()
    database_path = Path.cwd() / "netpulse.db"
    backup_path = backup_database(database_path)
    print(f"Backup: {backup_path}")
    engine, session_factory = create_database(f"sqlite:///{database_path}")
    try:
        with session_factory.begin() as session:
            if args.cleanup:
                print(f"Removed demo alerts: {cleanup_alerts(session)}")
            else:
                ids, skipped = seed_alerts(session)
                print(f"Inserted: {len(ids)}; skipped: {skipped}; inserted IDs: {ids}")
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()