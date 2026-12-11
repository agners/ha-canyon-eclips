"""Binary sensors of the Canyon ECLIPS system."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from canyon_eclips_ble import EclipsState
from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import EclipsConfigEntry, EclipsCoordinator
from .entity import EclipsEntity


@dataclass(frozen=True, kw_only=True)
class EclipsBinarySensorDescription(BinarySensorEntityDescription):
    value_fn: Callable[[EclipsState], bool | None]


BINARY_SENSORS: tuple[EclipsBinarySensorDescription, ...] = (
    EclipsBinarySensorDescription(
        key="charging",
        device_class=BinarySensorDeviceClass.BATTERY_CHARGING,
        value_fn=lambda state: state.charging,
    ),
    EclipsBinarySensorDescription(
        key="usb",
        translation_key="usb",
        device_class=BinarySensorDeviceClass.PLUG,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda state: state.usb_connected,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EclipsConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        EclipsBinarySensor(coordinator, description) for description in BINARY_SENSORS
    )


class EclipsBinarySensor(EclipsEntity, BinarySensorEntity):
    entity_description: EclipsBinarySensorDescription

    def __init__(
        self, coordinator: EclipsCoordinator, description: EclipsBinarySensorDescription
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description
        if description.translation_key is None:
            self._attr_translation_key = None

    @property
    def is_on(self) -> bool | None:
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
