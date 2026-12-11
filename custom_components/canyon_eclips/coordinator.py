"""Data update coordinator for the Canyon ECLIPS integration.

Passive by default: the battery level is read from the BLE advertisement without
connecting. A connection is only opened on demand (the Update button or a light
command) and dropped again right after, so the bike is not kept awake.
"""

from __future__ import annotations

import logging

from canyon_eclips_ble import (
    EclipsDevice,
    EclipsError,
    EclipsState,
    battery_level_from_advertisement,
)
from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import CONF_PASSKEY, DOMAIN

_LOGGER = logging.getLogger(__name__)

type EclipsConfigEntry = ConfigEntry[EclipsCoordinator]


class EclipsCoordinator(DataUpdateCoordinator[EclipsState | None]):
    """Tracks the bike: battery passively, everything else on demand.

    ``data`` holds the last full device-info read (``None`` until the first
    on-demand connection). ``battery_level`` is kept up to date from advertisements
    and survives even when no connection has ever been made.
    """

    config_entry: EclipsConfigEntry

    def __init__(self, hass: HomeAssistant, entry: EclipsConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=f"{DOMAIN} {entry.data[CONF_ADDRESS]}",
            update_interval=None,  # passive: never poll on a timer
        )
        self.address: str = entry.data[CONF_ADDRESS]
        self._passkey: str | None = entry.data.get(CONF_PASSKEY)
        self._device: EclipsDevice | None = None
        self.battery_level: int | None = None

    def _get_device(self) -> EclipsDevice:
        """Return the device bound to the latest known BLE handle."""
        ble_device = bluetooth.async_ble_device_from_address(
            self.hass, self.address, connectable=True
        )
        if ble_device is None:
            raise UpdateFailed("Bike is not in Bluetooth range")
        if self._device is None:
            self._device = EclipsDevice(ble_device, self._passkey)
        else:
            self._device.set_ble_device(ble_device)
        return self._device

    async def _async_update_data(self) -> EclipsState | None:
        """Connect once, read the full state, then disconnect."""
        device = self._get_device()
        try:
            state = await device.update()
        except EclipsError as err:
            raise UpdateFailed(str(err)) from err
        finally:
            await device.disconnect()
        if state.battery_level is not None:
            self.battery_level = state.battery_level
        return state

    async def async_set_light(self, front: bool, on: bool) -> None:
        """Switch a light on demand, read back the state, then disconnect."""
        try:
            device = self._get_device()
            if front:
                await device.set_front_light(on)
            else:
                await device.set_rear_light(on)
            state = await device.update()
        except (EclipsError, UpdateFailed) as err:
            raise HomeAssistantError(f"Could not switch light: {err}") from err
        finally:
            if self._device is not None:
                await self._device.disconnect()
        if state.battery_level is not None:
            self.battery_level = state.battery_level
        self.async_set_updated_data(state)

    @callback
    def async_start(self) -> CALLBACK_TYPE:
        """Listen passively for advertisements to keep the battery level current."""
        # Seed from the most recent advertisement, if the stack already has one.
        if service_info := bluetooth.async_last_service_info(
            self.hass, self.address, connectable=False
        ):
            self._update_battery(service_info)

        @callback
        def _advertisement(
            service_info: bluetooth.BluetoothServiceInfoBleak,
            change: bluetooth.BluetoothChange,
        ) -> None:
            self._update_battery(service_info)

        return bluetooth.async_register_callback(
            self.hass,
            _advertisement,
            bluetooth.BluetoothCallbackMatcher(address=self.address, connectable=False),
            bluetooth.BluetoothScanningMode.PASSIVE,
        )

    @callback
    def _update_battery(self, service_info: bluetooth.BluetoothServiceInfoBleak) -> None:
        level = battery_level_from_advertisement(service_info.manufacturer_data)
        if level is not None and level != self.battery_level:
            self.battery_level = level
            self.async_update_listeners()

    async def async_shutdown(self) -> None:
        await super().async_shutdown()
        if self._device is not None:
            await self._device.disconnect()
            self._device = None
