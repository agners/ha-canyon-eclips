"""Config flow tests."""

from canyon_eclips_ble import EclipsPairingError
from homeassistant.config_entries import SOURCE_BLUETOOTH, SOURCE_USER
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.canyon_eclips.const import DOMAIN

from .conftest import ADDRESS, SERVICE_INFO


async def _discover(hass: HomeAssistant):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_BLUETOOTH}, data=SERVICE_INFO
    )


async def test_bluetooth_discovery(hass: HomeAssistant, mock_device) -> None:
    result = await _discover(hass)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "pair"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"passkey": "000570"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {"address": ADDRESS, "passkey": "000570"}
    assert result["result"].unique_id == ADDRESS
    mock_device.pair.assert_awaited_once()
    mock_device.disconnect.assert_awaited()


async def test_invalid_passkey_then_pairing_error_then_success(
    hass: HomeAssistant, mock_device
) -> None:
    result = await _discover(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"passkey": "12"}
    )
    assert result["errors"] == {"passkey": "invalid_passkey"}
    mock_device.pair.assert_not_awaited()

    mock_device.pair.side_effect = EclipsPairingError("nope")
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"passkey": "111111"}
    )
    assert result["errors"] == {"base": "pairing_failed"}

    mock_device.pair.side_effect = None
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"passkey": "000570"}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY


async def test_already_configured(hass: HomeAssistant, mock_device) -> None:
    MockConfigEntry(
        domain=DOMAIN, unique_id=ADDRESS, data={"address": ADDRESS}
    ).add_to_hass(hass)
    result = await _discover(hass)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_user_flow_no_devices(hass: HomeAssistant) -> None:
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_USER}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "no_devices_found"
