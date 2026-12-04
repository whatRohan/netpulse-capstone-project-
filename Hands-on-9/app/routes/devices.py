from typing import Literal

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.db.database import get_session
from app.auth import get_current_user, require_admin
from app.repositories.analytics_repository import AnalyticsRepository
from app.repositories.sqlalchemy_device_repository import SQLAlchemyDeviceRepository
from app.schemas import (
    AlertResponse,
    DeviceCreate,
    DeviceAnalytics,
    DeviceResponse,
    DeviceStatusUpdate,
    DeviceSummary,
    ProbeResponse,
)
from app.services.device_service import DeviceService
from app.services.probe import simulate_device_probe

router = APIRouter()
DEFAULT_PAGE_SIZE = 10


def get_device_service(
    session: Session = Depends(get_session, scope="function"),
) -> DeviceService:
    return DeviceService(SQLAlchemyDeviceRepository(session))


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/analytics/devices", response_model=DeviceAnalytics, dependencies=[Depends(get_current_user)])
def device_analytics(session: Session = Depends(get_session, scope="function")) -> DeviceAnalytics:
    return AnalyticsRepository(session).device_analytics()


@router.post("/devices", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_admin)])
def register_device(
    device: DeviceCreate,
    service: DeviceService = Depends(get_device_service),
) -> DeviceResponse:
    return service.register_device(device)


@router.get("/devices/summary", response_model=DeviceSummary, dependencies=[Depends(get_current_user)])
def device_summary(service: DeviceService = Depends(get_device_service)) -> DeviceSummary:
    return service.get_device_summary()


@router.get("/devices", response_model=list[DeviceResponse], dependencies=[Depends(get_current_user)])
def list_devices(
    status: Literal["online", "offline"] | None = None,
    device_type: str | None = None,
    search: str | None = None,
    limit: int | None = Query(default=None, ge=1, le=100),
    offset: int | None = Query(default=None, ge=0),
    service: DeviceService = Depends(get_device_service),
) -> list[DeviceResponse]:
    if offset is not None and limit is None:
        limit = DEFAULT_PAGE_SIZE
    return service.list_devices(status, device_type, search, limit, offset)


@router.get("/devices/{device_id}/probe", response_model=ProbeResponse, dependencies=[Depends(get_current_user)])
async def probe_device(
    device_id: str,
    service: DeviceService = Depends(get_device_service),
) -> dict[str, str | bool]:
    service.get_device(device_id)
    return await simulate_device_probe(device_id)


@router.get("/devices/{device_id}", response_model=DeviceResponse, dependencies=[Depends(get_current_user)])
def get_device(
    device_id: str,
    service: DeviceService = Depends(get_device_service),
) -> DeviceResponse:
    return service.get_device(device_id)


@router.patch("/devices/{device_id}/status", response_model=DeviceResponse, dependencies=[Depends(require_admin)])
def update_device_status(
    device_id: str,
    update: DeviceStatusUpdate,
    service: DeviceService = Depends(get_device_service),
) -> DeviceResponse:
    return service.update_status(device_id, update.status)


@router.get("/alerts", response_model=list[AlertResponse], dependencies=[Depends(get_current_user)])
def list_alerts(service: DeviceService = Depends(get_device_service)) -> list[AlertResponse]:
    return service.list_alerts()
