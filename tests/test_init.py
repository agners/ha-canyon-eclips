"""Setup and entity tests."""

from unittest.mock import patch

import pytest
from canyon_eclips_ble import EclipsConnectionError, EclipsState
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.canyon_eclips.const import DOMAIN

from .conftest import ADDRESS


async def _setup(hass: HomeAssistant) -> MockConfigEntry:
    entry = MockConfigEntry(
        domain=DOMAIN, unique_id=ADDRESS, data={"address": ADDRESS, "passkey": "000570"}
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


async def _press_update(hass: HomeAssistant) -> None:
    await hass.services.async_call(
        "button",
        "press",
        {"entity_id": "button.canyon_eclips_update"},
        blocking=True,
    )


async def test_passive_battery_then_on_demand(hass: HomeAssistant, mock_device) -> None:
    entry = await _setup(hass)
    assert entry.state is ConfigEntryState.LOADED

    # Battery comes from the advertisement (manufacturer byte 0 == 4) without connecting.
    assert hass.states.get("sensor.canyon_eclips_battery").state == "4"
    mock_device.update.assert_not_called()

    # Everything that needs a connection is unavailable until the first read.
    assert hass.states.get("sensor.canyon_eclips_speed").state == "unavailable"
    assert hass.states.get("sensor.canyon_eclips_battery_voltage").state == "unavailable"
    assert hass.states.get("binary_sensor.canyon_eclips_charging").state == "unavailable"
    # Lights stay controllable (available) but their state is unknown.
    assert hass.states.get("light.canyon_eclips_front_light").state == "unknown"

    # Pressing Update connects once, reads the full state, then disconnects.
    await _press_update(hass)
    mock_device.update.assert_awaited()
    mock_device.disconnect.assert_awaited()

    assert hass.states.get("sensor.canyon_eclips_battery").state == "6"
    assert hass.states.get("sensor.canyon_eclips_speed").state == "0"
    assert hass.states.get("sensor.canyon_eclips_battery_voltage").state == "7.216"
    assert hass.states.get("sensor.canyon_eclips_battery_current").state == "538"
    assert hass.states.get("binary_sensor.canyon_eclips_charging").state == "on"
    assert hass.states.get("binary_sensor.canyon_eclips_usb_power").state == "on"
    assert hass.states.get("light.canyon_eclips_front_light").state == "off"
    assert hass.states.get("light.canyon_eclips_rear_light").state == "off"


async def test_asleep_measurements_unknown(hass: HomeAssistant, mock_device) -> None:
    """While the bike sleeps (Chg: 255) charging and live readings read unknown."""
    asleep = EclipsState.from_text(
        "Chg: 255, 0\niBat: -7 mA\nVBat: 8361 mV\nSOC: 95%\nUSB: 0\n"
        "FL: 0\nRL: 0\nPower State: 1\n"
    )
    mock_device.update.side_effect = None
    mock_device.update.return_value = asleep

    await _setup(hass)
    await _press_update(hass)

    assert hass.states.get("binary_sensor.canyon_eclips_charging").state == "unknown"
    assert hass.states.get("sensor.canyon_eclips_battery_current").state == "unknown"
    assert hass.states.get("sensor.canyon_eclips_battery_voltage").state == "unknown"
    # SOC still comes through (live fuel gauge).
    assert hass.states.get("sensor.canyon_eclips_battery").state == "95"


async def test_light_control(hass: HomeAssistant, mock_device) -> None:
    await _setup(hass)
    await hass.services.async_call(
        "light",
        "turn_on",
        {"entity_id": "light.canyon_eclips_front_light"},
        blocking=True,
    )
    mock_device.set_front_light.assert_awaited_once_with(True)
    assert hass.states.get("light.canyon_eclips_front_light").state == "on"
    assert hass.states.get("light.canyon_eclips_rear_light").state == "off"

    await hass.services.async_call(
        "light",
        "turn_on",
        {"entity_id": "light.canyon_eclips_rear_light"},
        blocking=True,
    )
    await hass.services.async_call(
        "light",
        "turn_off",
        {"entity_id": "light.canyon_eclips_front_light"},
        blocking=True,
    )
    mock_device.set_front_light.assert_awaited_with(False)
    assert hass.states.get("light.canyon_eclips_front_light").state == "off"
    assert hass.states.get("light.canyon_eclips_rear_light").state == "on"
    # Each on-demand action drops the connection again.
    mock_device.disconnect.assert_awaited()


async def test_light_error(hass: HomeAssistant, mock_device) -> None:
    await _setup(hass)
    mock_device.set_front_light.side_effect = EclipsConnectionError("gone")
    with pytest.raises(HomeAssistantError):
        await hass.services.async_call(
            "light",
            "turn_on",
            {"entity_id": "light.canyon_eclips_front_light"},
            blocking=True,
        )


async def test_setup_loads_without_device(hass: HomeAssistant, mock_device) -> None:
    """Passive setup succeeds even when the bike has not been seen yet."""
    with patch(
        "custom_components.canyon_eclips.coordinator.bluetooth.async_last_service_info",
        return_value=None,
    ):
        entry = MockConfigEntry(
            domain=DOMAIN, unique_id=ADDRESS, data={"address": ADDRESS}
        )
        entry.add_to_hass(hass)
        await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.LOADED
    assert hass.states.get("sensor.canyon_eclips_battery").state == "unavailable"


async def test_unload(hass: HomeAssistant, mock_device) -> None:
    entry = await _setup(hass)
    await _press_update(hass)  # open a connection so there is something to close
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert entry.state is ConfigEntryState.NOT_LOADED
    mock_device.disconnect.assert_awaited()
