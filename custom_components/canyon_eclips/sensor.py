"""Sensors of the Canyon ECLIPS system."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from canyon_eclips_ble import EclipsState
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    EntityCategory,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfSpeed,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import EclipsConfigEntry, EclipsCoordinator
from .entity import EclipsEntity


@dataclass(frozen=True, kw_only=True)
class EclipsSensorDescription(SensorEntityDescription):
    value_fn: Callable[[EclipsState], int | None]


SENSORS: tuple[EclipsSensorDescription, ...] = (
    EclipsSensorDescription(
        key="speed",
        device_class=SensorDeviceClass.SPEED,
        native_unit_of_measurement=UnitOfSpeed.KILOMETERS_PER_HOUR,
        state_class=SensorStateClass.MEASUREMENT,
        value_fn=lambda state: state.speed_kmh,
    ),
    EclipsSensorDescription(
        key="battery_voltage",
        translation_key="battery_voltage",
        device_class=SensorDeviceClass.VOLTAGE,
        native_unit_of_measurement=UnitOfElectricPotential.MILLIVOLT,
        suggested_unit_of_measurement=UnitOfElectricPotential.VOLT,
        suggested_display_precision=2,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        # Frozen while the bike sleeps; report unknown rather than a stale value.
        value_fn=lambda s: None if s.measurements_live is False else s.battery_voltage_mv,
    ),
    EclipsSensorDescription(
        key="battery_current",
        translation_key="battery_current",
        device_class=SensorDeviceClass.CURRENT,
        native_unit_of_measurement=UnitOfElectricCurrent.MILLIAMPERE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        # Frozen while the bike sleeps; report unknown rather than a stale value.
        value_fn=lambda s: None if s.measurements_live is False else s.battery_current_ma,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EclipsConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    entities: list[SensorEntity] = [EclipsBatterySensor(coordinator)]
    entities.extend(EclipsSensor(coordinator, description) for description in SENSORS)
    async_add_entities(entities)


class EclipsBatterySensor(EclipsEntity, SensorEntity):
    """Battery level, read passively from the advertisement (no connection)."""

    _attr_device_class = SensorDeviceClass.BATTERY
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: EclipsCoordinator) -> None:
        super().__init__(coordinator, "battery")
        self._attr_translation_key = None  # use the device class name (Battery)

    @property
    def available(self) -> bool:
        return self.coordinator.battery_level is not None

    @property
    def native_value(self) -> int | None:
        return self.coordinator.battery_level


class EclipsSensor(EclipsEntity, SensorEntity):
    entity_description: EclipsSensorDescription

    def __init__(
        self, coordinator: EclipsCoordinator, description: EclipsSensorDescription
    ) -> None:
        super().__init__(coordinator, description.key)
        self.entity_description = description
        if description.translation_key is None:
            # Use the device class name (Speed).
            self._attr_translation_key = None

    @property
    def native_value(self) -> int | None:
        if self.coordinator.data is None:
            return None
        return self.entity_description.value_fn(self.coordinator.data)
