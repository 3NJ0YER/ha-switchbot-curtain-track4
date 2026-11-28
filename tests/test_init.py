"""Tests for setup, entities and unload."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from homeassistant.components.bluetooth import BluetoothChange
from homeassistant.components.cover import DOMAIN as COVER_DOMAIN, CoverState
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import ATTR_ENTITY_ID, CONF_ADDRESS
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.switchbot_curtain_track4.const import (
    CONF_ENCRYPTION_KEY,
    CONF_KEY_ID,
    CONF_REVERSE_DIRECTION,
    DOMAIN,
)

from . import ADDRESS, KEY, KEY_ID, service_info

PKG = "custom_components.switchbot_curtain_track4"
COVER = "cover.curtain_track_4_eeff"
BATTERY = "sensor.curtain_track_4_eeff_battery"
RSSI = "sensor.curtain_track_4_eeff_signal_strength"


def _entry(options: dict | None = None) -> MockConfigEntry:
    return MockConfigEntry(
        domain=DOMAIN,
        title="Curtain Track 4 EEFF",
        unique_id=ADDRESS.lower(),
        data={CONF_ADDRESS: ADDRESS, CONF_KEY_ID: KEY_ID, CONF_ENCRYPTION_KEY: KEY},
        options=options or {},
    )


@pytest.fixture
def mock_bluetooth():
    """Device present, no real Bluetooth callbacks."""
    with (
        patch(
            f"{PKG}.bluetooth.async_ble_device_from_address",
            return_value=service_info().device,
        ),
        patch(f"{PKG}.coordinator.CurtainTrack4Coordinator.async_start", return_value=lambda: None),
        patch(
            "homeassistant.components.bluetooth.update_coordinator.async_address_present",
            return_value=True,
        ),
    ):
        yield


async def _setup(hass: HomeAssistant, entry: MockConfigEntry):
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry.runtime_data


@pytest.mark.usefixtures("mock_bluetooth")
async def test_setup_entities_unload(hass: HomeAssistant) -> None:
    """Advertisements update the entities; commands are sent; unload works."""
    entry = _entry()
    coordinator = await _setup(hass, entry)
    assert entry.state is ConfigEntryState.LOADED

    devices = dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
    assert len(devices) == 1
    device = devices[0]
    assert (dr.CONNECTION_BLUETOOTH, ADDRESS) in device.connections
    assert device.manufacturer == "SwitchBot"
    assert device.model == "Curtain Track 4"

    # SwitchBot 99 = almost closed -> closed with the default tolerance of 2.
    coordinator._async_handle_bluetooth_event(
        service_info(position=99), BluetoothChange.ADVERTISEMENT
    )
    await hass.async_block_till_done()
    state = hass.states.get(COVER)
    assert state.state == CoverState.CLOSED
    assert state.attributes["current_position"] == 1
    assert hass.states.get(BATTERY).state == str(0x4C)
    assert hass.states.get(RSSI).state == "-70"

    # Moving towards open.
    coordinator._async_handle_bluetooth_event(
        service_info(position=60, moving=True), BluetoothChange.ADVERTISEMENT
    )
    await hass.async_block_till_done()
    state = hass.states.get(COVER)
    assert state.state == CoverState.OPENING
    assert state.attributes["current_position"] == 40

    with patch(
        f"{PKG}.device.SwitchbotCurtainTrack4.set_position", AsyncMock(return_value=True)
    ) as move:
        await hass.services.async_call(
            COVER_DOMAIN, "open_cover", {ATTR_ENTITY_ID: COVER}, blocking=True
        )
        move.assert_awaited_once_with(0)
        move.reset_mock()
        await hass.services.async_call(
            COVER_DOMAIN,
            "set_cover_position",
            {ATTR_ENTITY_ID: COVER, "position": 30},
            blocking=True,
        )
        move.assert_awaited_once_with(70)

    with (
        patch(f"{PKG}.device.SwitchbotCurtainTrack4.stop", AsyncMock(side_effect=OSError("gone"))),
        pytest.raises(HomeAssistantError),
    ):
        await hass.services.async_call(
            COVER_DOMAIN, "stop_cover", {ATTR_ENTITY_ID: COVER}, blocking=True
        )

    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is ConfigEntryState.NOT_LOADED


@pytest.mark.usefixtures("mock_bluetooth")
async def test_reverse_direction(hass: HomeAssistant) -> None:
    """With reversed direction SwitchBot 0 is closed."""
    coordinator = await _setup(hass, _entry({CONF_REVERSE_DIRECTION: True}))
    coordinator._async_handle_bluetooth_event(
        service_info(position=0), BluetoothChange.ADVERTISEMENT
    )
    await hass.async_block_till_done()
    assert hass.states.get(COVER).state == CoverState.CLOSED

    with patch(
        f"{PKG}.device.SwitchbotCurtainTrack4.set_position", AsyncMock(return_value=True)
    ) as move:
        await hass.services.async_call(
            COVER_DOMAIN, "open_cover", {ATTR_ENTITY_ID: COVER}, blocking=True
        )
        move.assert_awaited_once_with(100)


async def test_not_ready_without_device(hass: HomeAssistant) -> None:
    """Setup is retried while the curtain has not been seen."""
    entry = _entry()
    entry.add_to_hass(hass)
    with patch(f"{PKG}.bluetooth.async_ble_device_from_address", return_value=None):
        await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY


@pytest.mark.usefixtures("mock_bluetooth")
async def test_unconfirmed_commands_start_reauth(hass: HomeAssistant) -> None:
    """Repeatedly unconfirmed commands plus a rejected key start re-auth."""
    entry = _entry()
    coordinator = await _setup(hass, entry)
    coordinator._async_handle_bluetooth_event(
        service_info(position=50), BluetoothChange.ADVERTISEMENT
    )
    with (
        patch(f"{PKG}.device.SwitchbotCurtainTrack4.set_position", AsyncMock(return_value=False)),
        patch(
            f"{PKG}.device.SwitchbotCurtainTrack4.verify_encryption_key",
            AsyncMock(return_value=False),
        ),
        patch(
            f"{PKG}.coordinator.bluetooth.async_ble_device_from_address",
            return_value=service_info().device,
        ),
    ):
        for _ in range(2):
            with pytest.raises(HomeAssistantError):
                await hass.services.async_call(
                    COVER_DOMAIN, "close_cover", {ATTR_ENTITY_ID: COVER}, blocking=True
                )
        await hass.async_block_till_done()
    flows = hass.config_entries.flow.async_progress_by_handler(DOMAIN)
    assert [flow["context"]["source"] for flow in flows] == ["reauth"]
