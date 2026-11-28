"""Tests for the config flow."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

from homeassistant.config_entries import SOURCE_BLUETOOTH, SOURCE_USER
from homeassistant.const import CONF_ADDRESS, CONF_PASSWORD, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry
from switchbot import SwitchbotAuthenticationError

from custom_components.switchbot_curtain_track4.const import (
    CONF_ENCRYPTION_KEY,
    CONF_END_TOLERANCE,
    CONF_KEY_ID,
    CONF_REVERSE_DIRECTION,
    DOMAIN,
)

from . import ADDRESS, KEY, KEY_ID, service_info

FLOW = "custom_components.switchbot_curtain_track4.config_flow"


@pytest.fixture(autouse=True)
def mock_setup_entry():
    """Do not set up the entry after the flow."""
    with patch(
        "custom_components.switchbot_curtain_track4.async_setup_entry", return_value=True
    ) as mock:
        yield mock


@pytest.fixture
def mock_ble_device():
    """The curtain is reachable."""
    with patch(
        f"{FLOW}.bluetooth.async_ble_device_from_address",
        return_value=service_info().device,
    ):
        yield


@pytest.fixture
def mock_verify():
    """The curtain accepts the key."""
    with patch(
        f"{FLOW}.SwitchbotCurtainTrack4.verify_encryption_key",
        AsyncMock(return_value=True),
    ) as mock:
        yield mock


async def _start_bluetooth(hass: HomeAssistant):
    return await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": SOURCE_BLUETOOTH}, data=service_info()
    )


@pytest.mark.usefixtures("mock_ble_device", "mock_verify")
async def test_bluetooth_manual_key(hass: HomeAssistant) -> None:
    """Discovery, then manual key entry."""
    result = await _start_bluetooth(hass)
    assert result["type"] is FlowResultType.MENU
    assert result["step_id"] == "encryption_key"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "manual"}
    )
    assert result["step_id"] == "manual"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_KEY_ID: "zz", CONF_ENCRYPTION_KEY: KEY}
    )
    assert result["errors"] == {CONF_KEY_ID: "invalid_key_id"}

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_KEY_ID: KEY_ID.upper(), CONF_ENCRYPTION_KEY: KEY}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {
        CONF_ADDRESS: ADDRESS,
        CONF_KEY_ID: KEY_ID,
        CONF_ENCRYPTION_KEY: KEY,
    }
    assert result["result"].unique_id == ADDRESS.lower()


@pytest.mark.usefixtures("mock_ble_device", "mock_verify")
async def test_account_key_password_not_stored(hass: HomeAssistant) -> None:
    """Key from the SwitchBot account; only key id and key are stored."""
    result = await _start_bluetooth(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "account"}
    )
    with patch(
        f"{FLOW}.SwitchbotCurtainTrack4.async_retrieve_encryption_key",
        AsyncMock(side_effect=SwitchbotAuthenticationError("nope")),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_USERNAME: "user@example.com", CONF_PASSWORD: "secret"}
        )
    assert result["errors"] == {"base": "auth_failed"}

    with patch(
        f"{FLOW}.SwitchbotCurtainTrack4.async_retrieve_encryption_key",
        AsyncMock(return_value={"key_id": KEY_ID, "encryption_key": KEY}),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_USERNAME: "user@example.com", CONF_PASSWORD: "secret"}
        )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert CONF_PASSWORD not in result["data"]
    assert CONF_USERNAME not in result["data"]
    assert result["data"][CONF_ENCRYPTION_KEY] == KEY


@pytest.mark.usefixtures("mock_ble_device")
async def test_key_rejected(hass: HomeAssistant) -> None:
    """The curtain rejects the key."""
    result = await _start_bluetooth(hass)
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "manual"}
    )
    with patch(
        f"{FLOW}.SwitchbotCurtainTrack4.verify_encryption_key",
        AsyncMock(return_value=False),
    ):
        result = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_KEY_ID: KEY_ID, CONF_ENCRYPTION_KEY: KEY}
        )
    assert result["errors"] == {"base": "key_rejected"}


async def test_other_switchbot_not_supported(hass: HomeAssistant) -> None:
    """Other SwitchBot devices are ignored."""
    result = await hass.config_entries.flow.async_init(
        DOMAIN,
        context={"source": SOURCE_BLUETOOTH},
        data=service_info(service_data=bytes.fromhex("7bc05a")),
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "not_supported"


async def test_already_configured(hass: HomeAssistant) -> None:
    """A configured curtain is not offered again."""
    MockConfigEntry(domain=DOMAIN, unique_id=ADDRESS.lower(), data={}).add_to_hass(hass)
    result = await _start_bluetooth(hass)
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "already_configured"


async def test_user_flow(hass: HomeAssistant) -> None:
    """Manual start lists discovered curtains."""
    with patch(f"{FLOW}.bluetooth.async_discovered_service_info", return_value=[]):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["reason"] == "no_devices_found"

    with patch(f"{FLOW}.bluetooth.async_discovered_service_info", return_value=[service_info()]):
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": SOURCE_USER})
    assert result["step_id"] == "user"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_ADDRESS: ADDRESS}
    )
    assert result["step_id"] == "encryption_key"


@pytest.mark.usefixtures("mock_ble_device", "mock_verify")
async def test_reauth(hass: HomeAssistant) -> None:
    """A new key replaces the old one."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=ADDRESS.lower(),
        data={CONF_ADDRESS: ADDRESS, CONF_KEY_ID: "01", CONF_ENCRYPTION_KEY: "0" * 32},
    )
    entry.add_to_hass(hass)
    result = await entry.start_reauth_flow(hass)
    assert result["step_id"] == "reauth_confirm"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"next_step_id": "manual"}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {CONF_KEY_ID: KEY_ID, CONF_ENCRYPTION_KEY: KEY}
    )
    assert result["type"] is FlowResultType.ABORT
    assert result["reason"] == "reauth_successful"
    assert entry.data[CONF_KEY_ID] == KEY_ID
    assert entry.data[CONF_ENCRYPTION_KEY] == KEY


async def test_options(hass: HomeAssistant) -> None:
    """Direction and tolerance can be changed."""
    entry = MockConfigEntry(domain=DOMAIN, unique_id=ADDRESS.lower(), data={})
    entry.add_to_hass(hass)
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["step_id"] == "init"
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {CONF_REVERSE_DIRECTION: True, CONF_END_TOLERANCE: 5.0}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert entry.options == {CONF_REVERSE_DIRECTION: True, CONF_END_TOLERANCE: 5}
