from app.logging_config import get_logger, safe_device_id
from app.repositories.contracts import DeviceRepository
from app.schemas import AlertResponse, DeviceCreate, DeviceResponse, DeviceSummary

logger = get_logger(__name__)


class DeviceAlreadyExistsError(Exception):
    def __init__(self, device_id: str) -> None:
        self.device_id = device_id
        super().__init__(f"Device '{device_id}' already exists")


class DeviceNotFoundError(Exception):
    def __init__(self, device_id: str) -> None:
        self.device_id = device_id
        super().__init__(f"Device '{device_id}' was not found")


class DeviceService:
    def __init__(self, repository: DeviceRepository) -> None:
        self._repository = repository

    def register_device(self, device: DeviceCreate) -> DeviceResponse:
        device_id = safe_device_id(device.device_id)
        logger.info("device_registration_requested", device_id=device_id)
        if self._repository.get_device(device.device_id) is not None:
            raise DeviceAlreadyExistsError(device.device_id)
        result = self._repository.add_device(device)
        logger.info("device_registered", device_id=device_id)
        return result

    def get_device(self, device_id: str) -> DeviceResponse:
        device = self._repository.get_device(device_id)
        if device is None:
            raise DeviceNotFoundError(device_id)
        return device

    def list_devices(
        self, status: str | None = None, device_type: str | None = None,
        search: str | None = None, limit: int | None = None, offset: int | None = None,
    ) -> list[DeviceResponse]:
        return self._repository.list_devices(status, device_type, search, limit, offset)

    def update_status(self, device_id: str, status: str) -> DeviceResponse:
        device = self.get_device(device_id)
        if device.status == status:
            return device

        updated = self._repository.update_status(device_id, status)
        logger.info(
            "device_status_changed",
            device_id=safe_device_id(device_id),
            previous_status=device.status,
            status=status,
        )
        if device.status == "online" and status == "offline":
            self._repository.add_alert(device_id, f"Device {device_id} went offline")
            logger.info("offline_alert_created", device_id=safe_device_id(device_id))
        return updated

    def get_device_summary(self) -> DeviceSummary:
        devices = self._repository.list_devices()
        online_count = sum(device.status == "online" for device in devices)
        return DeviceSummary(
            total_devices=len(devices),
            online_count=online_count,
            offline_count=len(devices) - online_count,
            device_types=sorted({device.device_type for device in devices}),
        )

    def list_alerts(self) -> list[AlertResponse]:
        return self._repository.list_alerts()
