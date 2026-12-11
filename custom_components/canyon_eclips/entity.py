"""Base entity for the Canyon ECLIPS integration."""

from __future__ import annotations

from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import EclipsCoordinator


class EclipsEntity(CoordinatorEntity[EclipsCoordinator]):
    """Entity of a Canyon ECLIPS system."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: EclipsCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._attr_translation_key = key
        self._attr_unique_id = f"{coordinator.address}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, coordinator.address)},
            connections={(CONNECTION_BLUETOOTH, coordinator.address)},
            manufacturer="Canyon",
            model="ECLIPS",
            name="Canyon ECLIPS",
            sw_version=coordinator.data.firmware_version if coordinator.data else None,
        )

    @property
    def available(self) -> bool:
        """Connection-backed entities are available once a read has succeeded."""
        return self.coordinator.data is not None
