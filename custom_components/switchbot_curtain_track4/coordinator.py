"""Coordinator for the SwitchBot Curtain Track 4."""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
import logging
from typing import TYPE_CHECKING

from homeassistant.components import bluetooth
from homeassistant.components.bluetooth.passive_update_coordinator import (
    PassiveBluetoothDataUpdateCoordinator,
)
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError

from .const import (
    CONF_ENCRYPTION_KEY,
    CONF_END_TOLERANCE,
    CONF_KEY_ID,
    CONF_REVERSE_DIRECTION,
    DEFAULT_END_TOLERANCE,
    DEFAULT_REVERSE_DIRECTION,
    DOMAIN,
)
from .device import SwitchbotCurtainTrack4
from .parser import parse_advertisement

if TYPE_CHECKING:
    from . import CurtainTrack4ConfigEntry

_LOGGER = logging.getLogger(__name__)

# Commands that got an answer but were not confirmed, in a row, before the key
# is checked and (if it really is wrong) a re-authentication is started.
_UNCONFIRMED_BEFORE_KEY_CHECK = 2

DIRECTION_OPENING = "opening"
DIRECTION_CLOSING = "closing"


class CurtainTrack4Coordinator(PassiveBluetoothDataUpdateCoordinator):
    """Receive advertisements and send commands for one curtain."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry: CurtainTrack4ConfigEntry,
        device: SwitchbotCurtainTrack4,
    ) -> None:
        """Initialize the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            entry.data["address"],
            bluetooth.BluetoothScanningMode.ACTIVE,
            connectable=True,
        )
        self.entry = entry
        self.device = device
        self.sb_position: int | None = None
        """Last SwitchBot position (0 = open, 100 = closed)."""
        self.moving = False
        self.battery: int | None = None
        self.rssi: int | None = None
        self._sb_direction: str | None = None
        """Direction in SwitchBot terms (opening = position decreasing)."""
        self._sb_target: int | None = None
        self._command_lock = asyncio.Lock()
        self._unconfirmed = 0

    # Options -----------------------------------------------------------------

    @property
    def reverse(self) -> bool:
        """Return True if the direction is reversed."""
        return self.entry.options.get(CONF_REVERSE_DIRECTION, DEFAULT_REVERSE_DIRECTION)

    @property
    def end_tolerance(self) -> int:
        """Return the end position tolerance in percent."""
        return int(self.entry.options.get(CONF_END_TOLERANCE, DEFAULT_END_TOLERANCE))

    @property
    def is_opening_sb(self) -> bool:
        """Return True if moving towards SwitchBot position 0."""
        return self.moving and self._sb_direction == DIRECTION_OPENING

    @property
    def is_closing_sb(self) -> bool:
        """Return True if moving towards SwitchBot position 100."""
        return self.moving and self._sb_direction == DIRECTION_CLOSING

    # Advertisements ----------------------------------------------------------

    @callback
    def _async_handle_bluetooth_event(
        self,
        service_info: bluetooth.BluetoothServiceInfoBleak,
        change: bluetooth.BluetoothChange,
    ) -> None:
        """Handle a Bluetooth advertisement."""
        if service_info.connectable:
            # Always connect through the adapter/proxy that heard it last.
            self.device.set_ble_device(service_info.device)
        self.rssi = service_info.rssi

        parsed = parse_advertisement(service_info.manufacturer_data, service_info.service_data)
        if parsed.position is not None:
            old = self.sb_position
            pos = parsed.position
            self.moving = bool(parsed.moving)
            if old is not None and pos != old:
                self._sb_direction = DIRECTION_OPENING if pos < old else DIRECTION_CLOSING
            elif self.moving and self._sb_direction is None and self._sb_target is not None:
                self._sb_direction = (
                    DIRECTION_OPENING if self._sb_target < pos else DIRECTION_CLOSING
                )
            if not self.moving:
                self._sb_direction = None
                if self._sb_target == pos:
                    self._sb_target = None
            self.sb_position = pos
        if parsed.battery is not None:
            self.battery = parsed.battery

        super()._async_handle_bluetooth_event(service_info, change)

    # Commands ----------------------------------------------------------------

    async def async_set_sb_position(self, sb_position: int) -> None:
        """Move to a SwitchBot position."""
        self._sb_target = sb_position
        if self.sb_position is not None and sb_position != self.sb_position:
            self._sb_direction = (
                DIRECTION_OPENING if sb_position < self.sb_position else DIRECTION_CLOSING
            )
        await self._async_run(lambda: self.device.set_position(sb_position))

    async def async_stop(self) -> None:
        """Stop the curtain."""
        self._sb_target = None
        await self._async_run(self.device.stop)

    async def _async_run(self, command: Callable[[], Awaitable[bool]]) -> None:
        """Send a command and translate the result into HA errors."""
        async with self._command_lock:
            try:
                confirmed = await command()
            except Exception as err:  # PySwitchbot / bleak raise many types
                _LOGGER.debug("Command failed: %r", err)
                raise HomeAssistantError(
                    translation_domain=DOMAIN,
                    translation_key="command_failed",
                    translation_placeholders={"error": str(err) or repr(err)},
                ) from err

            if confirmed:
                self._unconfirmed = 0
                self.async_update_listeners()
                return

            self._unconfirmed += 1
            if self._unconfirmed >= _UNCONFIRMED_BEFORE_KEY_CHECK:
                self._unconfirmed = 0
                self.entry.async_create_background_task(
                    self.hass, self._async_check_key(), "switchbot_curtain_track4_key_check"
                )
            raise HomeAssistantError(
                translation_domain=DOMAIN, translation_key="command_not_confirmed"
            )

    async def _async_check_key(self) -> None:
        """Start re-authentication if the stored key is rejected by the device."""
        ble_device = bluetooth.async_ble_device_from_address(
            self.hass, self.address, connectable=True
        )
        if ble_device is None:
            return
        async with self._command_lock:
            try:
                valid = await SwitchbotCurtainTrack4.verify_encryption_key(
                    ble_device,
                    self.entry.data[CONF_KEY_ID],
                    self.entry.data[CONF_ENCRYPTION_KEY],
                )
            except Exception:  # noqa: BLE001 - never let the check itself fail loudly
                _LOGGER.debug("Key check could not be completed", exc_info=True)
                return
        if not valid:
            _LOGGER.warning(
                "The encryption key of %s was rejected, starting re-authentication",
                self.entry.title,
            )
            self.entry.async_start_reauth(self.hass)
