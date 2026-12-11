"""Front and rear light of the Canyon ECLIPS system."""

from __future__ import annotations

from typing import Any, ClassVar

from homeassistant.components.light import ColorMode, LightEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import EclipsConfigEntry, EclipsCoordinator
from .entity import EclipsEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: EclipsConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator = entry.runtime_data
    async_add_entities(
        [EclipsLight(coordinator, front=True), EclipsLight(coordinator, front=False)]
    )


class EclipsLight(EclipsEntity, LightEntity):
    """A light that can only be switched on and off."""

    _attr_color_mode = ColorMode.ONOFF
    _attr_supported_color_modes: ClassVar[set[ColorMode]] = {ColorMode.ONOFF}

    def __init__(self, coordinator: EclipsCoordinator, front: bool) -> None:
        super().__init__(coordinator, "front_light" if front else "rear_light")
        self._front = front

    @property
    def available(self) -> bool:
        # Controllable on demand even before the first read; the command connects.
        return True

    @property
    def is_on(self) -> bool | None:
        state = self.coordinator.data
        if state is None:
            return None
        return state.front_light if self._front else state.rear_light

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_light(self._front, True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.async_set_light(self._front, False)
