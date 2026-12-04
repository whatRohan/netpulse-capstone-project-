from typing import Protocol

from app.schemas import AlertResponse, DeviceCreate, DeviceResponse


class DeviceRepository(Protocol):
    def add_device(self, device: DeviceCreate) -> DeviceResponse: ...

    def get_device(self, device_id: str) -> DeviceResponse | None: ...

    def list_devices(
        self, status: str | None = None, device_type: str | None = None,
        search: str | None = None, limit: int | None = None, offset: int | None = None,
    ) -> list[DeviceResponse]: ...

    def update_status(self, device_id: str, status: str) -> DeviceResponse: ...

    def add_alert(self, device_id: str, message: str) -> AlertResponse: ...

    def list_alerts(self) -> list[AlertResponse]: ...
