"""Base entity for the SwitchBot Curtain Track 4."""

from __future__ import annotations

from homeassistant.components.bluetooth.passive_update_coordinator import (
    PassiveBluetoothCoordinatorEntity,
)
from homeassistant.helpers.device_registry import CONNECTION_BLUETOOTH, DeviceInfo

from .const import MANUFACTURER, MODEL_NAME
from .coordinator import CurtainTrack4Coordinator


class CurtainTrack4Entity(PassiveBluetoothCoordinatorEntity[CurtainTrack4Coordinator]):
    """Common entity for all platforms."""

    _attr_has_entity_name = True

    def __init__(self, coordinator: CurtainTrack4Coordinator, key: str) -> None:
        """Initialize the entity."""
        super().__init__(coordinator)
        address = coordinator.address
        self._attr_unique_id = f"{address.replace(':', '').lower()}_{key}"
        self._attr_device_info = DeviceInfo(
            connections={(CONNECTION_BLUETOOTH, address)},
            manufacturer=MANUFACTURER,
            model=MODEL_NAME,
            name=coordinator.entry.title,
        )
