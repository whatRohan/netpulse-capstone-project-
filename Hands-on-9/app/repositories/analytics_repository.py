from sqlalchemy import and_, case, func, or_, select
from sqlalchemy.orm import Session, aliased

from app.db.models import AlertRow, DeviceRow
from app.schemas import DeviceAlertCount, DeviceAnalytics, DeviceTypeAnalytics, LatestDeviceAlert


class AnalyticsRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def device_analytics(self) -> DeviceAnalytics:
        totals = self._session.execute(select(
            func.count(DeviceRow.device_id),
            func.coalesce(func.sum(case((DeviceRow.status == "online", 1), else_=0)), 0),
            func.coalesce(func.sum(case((DeviceRow.status == "offline", 1), else_=0)), 0),
        )).one()
        grouped = self._session.execute(
            select(DeviceRow.device_type, DeviceRow.status, func.count(DeviceRow.device_id))
            .where(and_(DeviceRow.device_type.is_not(None), or_(DeviceRow.status == "online", DeviceRow.status == "offline")))
            .group_by(DeviceRow.device_type, DeviceRow.status)
            .order_by(DeviceRow.device_type, DeviceRow.status)
        ).all()
        by_type: dict[str, DeviceTypeAnalytics] = {}
        for device_type, status, count in grouped:
            group = by_type.setdefault(device_type, DeviceTypeAnalytics(device_type=device_type, total=0, online=0, offline=0))
            group.total += count
            if status == "online":
                group.online += count
            else:
                group.offline += count

        counts = self._session.execute(
            select(DeviceRow.device_id, DeviceRow.name, func.count(AlertRow.id).label("alert_count"))
            .outerjoin(AlertRow, DeviceRow.device_id == AlertRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name)
            .order_by(DeviceRow.device_id)
        ).all()
        repeated = self._session.execute(
            select(DeviceRow.device_id, DeviceRow.name, func.count(AlertRow.id).label("alert_count"))
            .join(AlertRow, DeviceRow.device_id == AlertRow.device_id)
            .group_by(DeviceRow.device_id, DeviceRow.name)
            .having(func.count(AlertRow.id) > 1)
            .order_by(func.count(AlertRow.id).desc(), DeviceRow.device_id)
        ).all()
        candidate = aliased(AlertRow)
        latest_id = (
            select(candidate.id)
            .where(candidate.device_id == DeviceRow.device_id)
            .order_by(candidate.timestamp.desc(), candidate.id.desc())
            .limit(1)
            .correlate(DeviceRow)
            .scalar_subquery()
        )
        latest = self._session.execute(
            select(AlertRow.id, DeviceRow.device_id, DeviceRow.name, AlertRow.message, AlertRow.timestamp)
            .join(AlertRow, AlertRow.id == latest_id)
            .order_by(AlertRow.timestamp.desc(), AlertRow.id.desc())
        ).all()
        return DeviceAnalytics(
            total_devices=totals[0], online_devices=totals[1], offline_devices=totals[2],
            by_type=list(by_type.values()),
            total_alerts=self._session.scalar(select(func.count(AlertRow.id))) or 0,
            alerts_by_device=[DeviceAlertCount(device_id=row.device_id, name=row.name, alert_count=row.alert_count) for row in counts],
            repeated_alert_devices=[DeviceAlertCount(device_id=row.device_id, name=row.name, alert_count=row.alert_count) for row in repeated],
            latest_alerts=[LatestDeviceAlert(id=row.id, device_id=row.device_id, name=row.name, message=row.message, timestamp=row.timestamp) for row in latest],
        )