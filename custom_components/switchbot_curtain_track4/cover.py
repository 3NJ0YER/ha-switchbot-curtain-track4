"""Cover entity for the SwitchBot Curtain Track 4."""

from __future__ import annotations

from typing import Any

from homeassistant.components.cover import (
    ATTR_POSITION,
    CoverDeviceClass,
    CoverEntity,
    CoverEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import CurtainTrack4ConfigEntry
from .coordinator import CurtainTrack4Coordinator
from .entity import CurtainTrack4Entity
from .parser import ha_to_switchbot, switchbot_to_ha

PARALLEL_UPDATES = 0


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CurtainTrack4ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the cover."""
    async_add_entities([CurtainTrack4Cover(entry.runtime_data)])


class CurtainTrack4Cover(CurtainTrack4Entity, CoverEntity):
    """The curtain."""

    _attr_name = None
    _attr_device_class = CoverDeviceClass.CURTAIN
    _attr_supported_features = (
        CoverEntityFeature.OPEN
        | CoverEntityFeature.CLOSE
        | CoverEntityFeature.STOP
        | CoverEntityFeature.SET_POSITION
    )

    def __init__(self, coordinator: CurtainTrack4Coordinator) -> None:
        """Initialize the cover."""
        super().__init__(coordinator, "cover")

    @property
    def current_cover_position(self) -> int | None:
        """Return the position (0 = closed, 100 = open)."""
        sb_position = self.coordinator.sb_position
        if sb_position is None:
            return None
        return switchbot_to_ha(sb_position, self.coordinator.reverse)

    @property
    def is_closed(self) -> bool | None:
        """Return True if the curtain is closed (within the end tolerance)."""
        position = self.current_cover_position
        if position is None:
            return None
        return position <= self.coordinator.end_tolerance

    @property
    def is_opening(self) -> bool:
        """Return True while opening."""
        if self.coordinator.reverse:
            return self.coordinator.is_closing_sb
        return self.coordinator.is_opening_sb

    @property
    def is_closing(self) -> bool:
        """Return True while closing."""
        if self.coordinator.reverse:
            return self.coordinator.is_opening_sb
        return self.coordinator.is_closing_sb

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return the raw SwitchBot position for troubleshooting."""
        return {"switchbot_position": self.coordinator.sb_position}

    async def _async_move_to(self, ha_position: int) -> None:
        await self.coordinator.async_set_sb_position(
            ha_to_switchbot(ha_position, self.coordinator.reverse)
        )
        self.async_write_ha_state()

    async def async_open_cover(self, **kwargs: Any) -> None:
        """Open the curtain."""
        await self._async_move_to(100)

    async def async_close_cover(self, **kwargs: Any) -> None:
        """Close the curtain."""
        await self._async_move_to(0)

    async def async_set_cover_position(self, **kwargs: Any) -> None:
        """Move to a position."""
        await self._async_move_to(int(kwargs[ATTR_POSITION]))

    async def async_stop_cover(self, **kwargs: Any) -> None:
        """Stop the curtain."""
        await self.coordinator.async_stop()
        self.async_write_ha_state()
