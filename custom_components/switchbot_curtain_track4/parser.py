"""Advertisement parsing for the SwitchBot Curtain Track 4.

This module has no Home Assistant imports so it can be unit tested on its own.

What is known (observed on one device, firmware as of November 2026):

* Manufacturer data, company id 2409 (0x0969, Woan/SwitchBot), 14 bytes:
  bytes 0-5 are the device MAC, byte 8 bit 0-6 is the position
  (0 = fully open, 100 = fully closed), byte 8 bit 7 is set while moving.
  Byte 12 carried the same battery value as the service data.
* Service data for UUID FD3D, 7 bytes: byte 2 bit 0-6 is the battery level
  in percent; the last four bytes are the product id ``00 10 C8 E0``
  (0x10C8E0 = 1100000). Newer SwitchBot products all use this pattern
  (``00``/``01`` + 3-byte product id, e.g. Hub 3 = ``00 10 B9 40``);
  PySwitchbot (3.15.1) does not know ``10 C8 E0``.

Uncertain: whether the leading byte can also be ``01`` for this model (other
products use it, so it is accepted) and whether other firmware versions send
a different layout.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

SWITCHBOT_MANUFACTURER_ID = 2409
SWITCHBOT_SERVICE_DATA_UUID = "0000fd3d-0000-1000-8000-00805f9b34fb"

CURTAIN_TRACK_4_PRODUCT_ID = bytes.fromhex("10c8e0")
CURTAIN_TRACK_4_MODEL_IDS = frozenset(
    {b"\x00" + CURTAIN_TRACK_4_PRODUCT_ID, b"\x01" + CURTAIN_TRACK_4_PRODUCT_ID}
)

_POSITION_INDEX = 8
_BATTERY_INDEX = 2


@dataclass(frozen=True, slots=True)
class CurtainAdvertisement:
    """State read from one advertisement (SwitchBot orientation)."""

    position: int | None
    """SwitchBot position: 0 = open, 100 = closed."""
    moving: bool | None
    battery: int | None


def is_curtain_track_4(service_data: Mapping[str, bytes]) -> bool:
    """Return True if the service data identifies a Curtain Track 4."""
    data = service_data.get(SWITCHBOT_SERVICE_DATA_UUID)
    if not data or len(data) <= 5:
        return False
    # Same two places PySwitchbot looks for 4-byte model ids.
    return data[-4:] in CURTAIN_TRACK_4_MODEL_IDS or data[-5:-1] in CURTAIN_TRACK_4_MODEL_IDS


def parse_advertisement(
    manufacturer_data: Mapping[int, bytes], service_data: Mapping[str, bytes]
) -> CurtainAdvertisement:
    """Parse position, motion and battery from an advertisement."""
    position: int | None = None
    moving: bool | None = None
    battery: int | None = None

    mfr = manufacturer_data.get(SWITCHBOT_MANUFACTURER_ID)
    if mfr and len(mfr) > _POSITION_INDEX:
        raw = mfr[_POSITION_INDEX]
        if (raw & 0x7F) <= 100:
            position = raw & 0x7F
            moving = bool(raw & 0x80)

    svc = service_data.get(SWITCHBOT_SERVICE_DATA_UUID)
    if svc and len(svc) > _BATTERY_INDEX and (svc[_BATTERY_INDEX] & 0x7F) <= 100:
        battery = svc[_BATTERY_INDEX] & 0x7F

    return CurtainAdvertisement(position=position, moving=moving, battery=battery)


def switchbot_to_ha(position: int, reverse: bool) -> int:
    """Convert a SwitchBot position (0 = open) to HA (100 = open)."""
    return position if reverse else 100 - position


def ha_to_switchbot(position: int, reverse: bool) -> int:
    """Convert an HA position (100 = open) to SwitchBot (0 = open)."""
    position = max(0, min(100, position))
    return position if reverse else 100 - position
