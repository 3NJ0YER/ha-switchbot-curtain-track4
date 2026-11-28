"""Tests for the advertisement parser."""

from __future__ import annotations

from custom_components.switchbot_curtain_track4.parser import (
    ha_to_switchbot,
    is_curtain_track_4,
    parse_advertisement,
    switchbot_to_ha,
)

from . import SERVICE_DATA, SERVICE_UUID, manufacturer_data


def test_detects_curtain_track_4() -> None:
    """The product id at the end of the service data identifies the model."""
    assert is_curtain_track_4({SERVICE_UUID: SERVICE_DATA})
    assert is_curtain_track_4({SERVICE_UUID: bytes.fromhex("00204c0110c8e0")})


def test_rejects_other_devices() -> None:
    """Other SwitchBot devices are not picked up."""
    # Curtain 3 (model character "{" in the first byte).
    assert not is_curtain_track_4({SERVICE_UUID: bytes.fromhex("7bc05a")})
    # Hub 3 product id.
    assert not is_curtain_track_4({SERVICE_UUID: bytes.fromhex("00204c0010b940")})
    assert not is_curtain_track_4({})
    assert not is_curtain_track_4({SERVICE_UUID: b""})


def test_parse_position_battery_motion() -> None:
    """Position, motion and battery are read from the advertisement."""
    parsed = parse_advertisement(
        {2409: manufacturer_data(42, moving=True)}, {SERVICE_UUID: SERVICE_DATA}
    )
    assert parsed.position == 42
    assert parsed.moving is True
    assert parsed.battery == 0x4C

    parsed = parse_advertisement({2409: manufacturer_data(100)}, {})
    assert parsed.position == 100
    assert parsed.moving is False
    assert parsed.battery is None


def test_parse_ignores_invalid_values() -> None:
    """Out-of-range values and short payloads are ignored."""
    parsed = parse_advertisement({2409: manufacturer_data(0x7F)}, {SERVICE_UUID: b"\x00\x00\xff"})
    assert parsed.position is None
    assert parsed.battery is None
    assert parse_advertisement({2409: b"\x00" * 5}, {}).position is None


def test_position_conversion() -> None:
    """HA uses 100 = open, SwitchBot 0 = open."""
    assert switchbot_to_ha(0, reverse=False) == 100
    assert switchbot_to_ha(100, reverse=False) == 0
    assert switchbot_to_ha(30, reverse=True) == 30
    assert ha_to_switchbot(100, reverse=False) == 0
    assert ha_to_switchbot(25, reverse=False) == 75
    assert ha_to_switchbot(25, reverse=True) == 25
    assert ha_to_switchbot(150, reverse=False) == 0
