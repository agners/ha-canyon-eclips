"""Config flow for the Canyon ECLIPS integration."""

from __future__ import annotations

import re
from typing import Any

import voluptuous as vol
from canyon_eclips_ble import LOCAL_NAME, EclipsDevice, EclipsError, EclipsPairingError
from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_discovered_service_info,
)
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_ADDRESS

from .const import CONF_PASSKEY, DOMAIN

PAIR_SCHEMA = vol.Schema({vol.Required(CONF_PASSKEY): str})


class EclipsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Discover a bike, ask for its passkey and bond with it."""

    VERSION = 1

    def __init__(self) -> None:
        self._discovery: BluetoothServiceInfoBleak | None = None
        self._discovered: dict[str, BluetoothServiceInfoBleak] = {}

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> ConfigFlowResult:
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        self._discovery = discovery_info
        self.context["title_placeholders"] = {"address": discovery_info.address}
        return await self.async_step_pair()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if user_input is not None:
            address = user_input[CONF_ADDRESS]
            await self.async_set_unique_id(address, raise_on_progress=False)
            self._abort_if_unique_id_configured()
            self._discovery = self._discovered[address]
            return await self.async_step_pair()

        configured = self._async_current_ids(include_ignore=False)
        self._discovered = {
            info.address: info
            for info in async_discovered_service_info(self.hass, connectable=True)
            if info.name == LOCAL_NAME and info.address not in configured
        }
        if not self._discovered:
            return self.async_abort(reason="no_devices_found")
        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {vol.Required(CONF_ADDRESS): vol.In(list(self._discovered))}
            ),
        )

    async def async_step_pair(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        assert self._discovery is not None
        address = self._discovery.address
        errors: dict[str, str] = {}

        if user_input is not None:
            passkey = user_input[CONF_PASSKEY].strip()
            if not re.fullmatch(r"\d{6}", passkey):
                errors[CONF_PASSKEY] = "invalid_passkey"
            else:
                device = EclipsDevice(self._discovery.device, passkey)
                try:
                    await device.pair()
                    await device.update()
                except EclipsPairingError:
                    errors["base"] = "pairing_failed"
                except EclipsError:
                    errors["base"] = "cannot_connect"
                finally:
                    await device.disconnect()
                if not errors:
                    return self.async_create_entry(
                        title=f"Canyon ECLIPS {address[-5:]}",
                        data={CONF_ADDRESS: address, CONF_PASSKEY: passkey},
                    )

        return self.async_show_form(
            step_id="pair",
            data_schema=self.add_suggested_values_to_schema(PAIR_SCHEMA, user_input),
            description_placeholders={"address": address},
            errors=errors,
        )
