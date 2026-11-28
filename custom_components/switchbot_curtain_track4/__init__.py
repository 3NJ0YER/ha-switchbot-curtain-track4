"""SwitchBot Curtain Track 4 over Bluetooth, without a hub.

The official SwitchBot integration does not support this model yet. This
integration reuses PySwitchbot (bundled with Home Assistant) for the
encrypted BLE connection and sends Curtain 3 commands.
"""

from __future__ import annotations

from homeassistant.components import bluetooth
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_ADDRESS, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady

from .const import CONF_ENCRYPTION_KEY, CONF_KEY_ID, DOMAIN
from .coordinator import CurtainTrack4Coordinator
from .device import SwitchbotCurtainTrack4

PLATFORMS: list[Platform] = [Platform.COVER, Platform.SENSOR]

type CurtainTrack4ConfigEntry = ConfigEntry[CurtainTrack4Coordinator]


async def async_setup_entry(hass: HomeAssistant, entry: CurtainTrack4ConfigEntry) -> bool:
    """Set up a Curtain Track 4 from a config entry."""
    address: str = entry.data[CONF_ADDRESS]
    ble_device = bluetooth.async_ble_device_from_address(hass, address.upper(), connectable=True)
    if ble_device is None:
        raise ConfigEntryNotReady(
            translation_domain=DOMAIN,
            translation_key="device_not_found",
            translation_placeholders={"address": address},
        )

    try:
        device = SwitchbotCurtainTrack4(
            ble_device, entry.data[CONF_KEY_ID], entry.data[CONF_ENCRYPTION_KEY]
        )
    except ValueError as err:
        raise ConfigEntryAuthFailed(
            translation_domain=DOMAIN, translation_key="invalid_key_stored"
        ) from err

    coordinator = CurtainTrack4Coordinator(hass, entry, device)
    entry.runtime_data = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(coordinator.async_start())
    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: CurtainTrack4ConfigEntry) -> bool:
    """Unload a config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def _async_update_listener(hass: HomeAssistant, entry: CurtainTrack4ConfigEntry) -> None:
    """Reload when the options change."""
    await hass.config_entries.async_reload(entry.entry_id)
