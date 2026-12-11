"""Fixtures for the Canyon ECLIPS tests."""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData
from canyon_eclips_ble import EclipsState
from home_assistant_bluetooth import BluetoothServiceInfoBleak

ADDRESS = "FA:00:00:00:00:01"
REPLY = (
    "UID: cps_02\nChg: 3, 0\niBat: 538 mA\nVBat: 7216 mV\nSOC: 6%\nUSB: 1\nFL: 0\nRL: 0\n"
    "Speed: 0 km/h\nFW: 0.1.2\nPower State: 2\nEEPROM_Ver: 0006\n"
)
_BLE_DEVICE = BLEDevice(ADDRESS, "Canyon Power Supply", {})
SERVICE_INFO = BluetoothServiceInfoBleak(
    name="Canyon Power Supply",
    address=ADDRESS,
    rssi=-60,
    manufacturer_data={0x0EC7: b"\x04"},
    service_data={},
    service_uuids=[],
    source="local",
    device=_BLE_DEVICE,
    advertisement=AdvertisementData(
        local_name="Canyon Power Supply",
        manufacturer_data={0x0EC7: b"\x04"},
        service_data={},
        service_uuids=[],
        tx_power=None,
        rssi=-60,
        platform_data=(),
    ),
    time=0,
    connectable=True,
    tx_power=None,
)


@pytest.fixture(autouse=True)
def auto_enable(enable_custom_integrations, enable_bluetooth):
    """Load the custom integration and a mocked Bluetooth stack."""


@pytest.fixture
def mock_device():
    """A fake bike whose lights follow the commands it receives."""
    device = MagicMock()
    device.is_connected = True
    lights = {"FL": 0, "RL": 0}

    def _state() -> EclipsState:
        text = REPLY.replace("FL: 0", f"FL: {lights['FL']}").replace(
            "RL: 0", f"RL: {lights['RL']}"
        )
        return EclipsState.from_text(text)

    async def _front(on: bool) -> None:
        lights["FL"] = int(on)

    async def _rear(on: bool) -> None:
        lights["RL"] = int(on)

    device.pair = AsyncMock()
    device.disconnect = AsyncMock()
    device.update = AsyncMock(side_effect=_state)
    device.set_front_light = AsyncMock(side_effect=_front)
    device.set_rear_light = AsyncMock(side_effect=_rear)
    with (
        patch(
            "custom_components.canyon_eclips.config_flow.EclipsDevice",
            return_value=device,
        ),
        patch(
            "custom_components.canyon_eclips.coordinator.EclipsDevice",
            return_value=device,
        ),
        patch(
            "custom_components.canyon_eclips.coordinator.bluetooth."
            "async_ble_device_from_address",
            return_value=_BLE_DEVICE,
        ),
        patch(
            "custom_components.canyon_eclips.coordinator.bluetooth."
            "async_last_service_info",
            return_value=SERVICE_INFO,
        ),
    ):
        yield device
