"""Button to read the full ECLIPS state on demand (one connection, then disconnect)."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import EclipsConfigEntry, EclipsCoordinator
from .entity import EclipsEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EclipsConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([EclipsUpdateButton(entry.runtime_data)])


class EclipsUpdateButton(EclipsEntity, ButtonEntity):
    """Connects once to refresh the detailed sensors, then disconnects."""

    def __init__(self, coordinator: EclipsCoordinator) -> None:
        super().__init__(coordinator, "update")

    @property
    def available(self) -> bool:
        # Always pressable; the press connects on demand and reports any error.
        return True

    async def async_press(self) -> None:
        await self.coordinator.async_request_refresh()
