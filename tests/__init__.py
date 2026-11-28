"""Tests for the SwitchBot Curtain Track 4 integration."""

from __future__ import annotations

from bleak.backends.device import BLEDevice
from bleak.backends.scanner import AdvertisementData
from homeassistant.components.bluetooth import BluetoothServiceInfoBleak

# Fake address. The payload layout matches a real Curtain Track 4, the MAC
# bytes inside the manufacturer data are replaced by the fake address.
ADDRESS = "AA:BB:CC:DD:EE:FF"
SERVICE_UUID = "0000fd3d-0000-1000-8000-00805f9b34fb"
SERVICE_DATA = bytes.fromhex("00204c0010c8e0")
KEY_ID = "ab"
KEY = "00112233445566778899aabbccddeeff"


def manufacturer_data(position: int, moving: bool = False) -> bytes:
    """Return manufacturer data with the given SwitchBot position."""
    return (
        bytes.fromhex("aabbccddeeff")
        + bytes.fromhex("7e03")
        + bytes([position | (0x80 if moving else 0)])
        + bytes.fromhex("1103204cd0")
    )


def service_info(
    position: int = 0,
    moving: bool = False,
    service_data: bytes = SERVICE_DATA,
    rssi: int = -70,
) -> BluetoothServiceInfoBleak:
    """Return a service info as Home Assistant would deliver it."""
    mfr = {2409: manufacturer_data(position, moving)}
    svc = {SERVICE_UUID: service_data}
    return BluetoothServiceInfoBleak(
        name="WoCurtain",
        address=ADDRESS,
        rssi=rssi,
        manufacturer_data=mfr,
        service_data=svc,
        service_uuids=[],
        source="local",
        device=BLEDevice(ADDRESS, "WoCurtain", None),
        advertisement=AdvertisementData(
            local_name=None,
            manufacturer_data=mfr,
            service_data=svc,
            service_uuids=[],
            tx_power=None,
            rssi=rssi,
            platform_data=(),
        ),
        connectable=True,
        time=0,
        tx_power=None,
    )
