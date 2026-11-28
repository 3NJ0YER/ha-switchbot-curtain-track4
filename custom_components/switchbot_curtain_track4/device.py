"""BLE device class for the SwitchBot Curtain Track 4.

The Curtain Track 4 only accepts encrypted commands (same scheme as the
SwitchBot locks). Unencrypted commands make it drop the connection
(disconnect reason 0x13). The command set itself is the one of Curtain 3.
"""

from __future__ import annotations

import logging

from bleak.backends.device import BLEDevice
from switchbot import SwitchbotModel
from switchbot.devices.device import SwitchbotEncryptedDevice

_LOGGER = logging.getLogger(__name__)

_COMMAND_POSITION = "570f450105ff{position:02x}"
_COMMAND_STOP = "570f450001"

# Only used as a label by PySwitchbot. CURTAIN_3 does not exist in older
# PySwitchbot releases (e.g. 2.9.0 bundled with Home Assistant 2026.10).
_MODEL = getattr(SwitchbotModel, "CURTAIN_3", SwitchbotModel.CURTAIN)


class SwitchbotCurtainTrack4(SwitchbotEncryptedDevice):
    """Encrypted SwitchBot device using the Curtain 3 command set."""

    _model = _MODEL

    def set_ble_device(self, ble_device: BLEDevice) -> None:
        """Use the most recent BLEDevice (e.g. a different Bluetooth proxy)."""
        # PySwitchbot has no public setter for this.
        self._device = ble_device

    async def set_position(self, position: int) -> bool:
        """Move to a SwitchBot position (0 = open, 100 = closed)."""
        position = max(0, min(100, position))
        result = await self._send_command(_COMMAND_POSITION.format(position=position))
        _LOGGER.debug("Response to position %s: %s", position, result and result.hex())
        return self._check_command_result(result, 0, {1})

    async def stop(self) -> bool:
        """Stop moving."""
        result = await self._send_command(_COMMAND_STOP)
        _LOGGER.debug("Response to stop: %s", result and result.hex())
        return self._check_command_result(result, 0, {1})
