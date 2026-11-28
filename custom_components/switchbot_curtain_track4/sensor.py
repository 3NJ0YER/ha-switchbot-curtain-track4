"""Battery and signal strength sensors for the SwitchBot Curtain Track 4."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.const import (
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    EntityCategory,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from . import CurtainTrack4ConfigEntry
from .coordinator import CurtainTrack4Coordinator
from .entity import CurtainTrack4Entity

PARALLEL_UPDATES = 0


@dataclass(frozen=True, kw_only=True)
class CurtainTrack4SensorDescription(SensorEntityDescription):
    """Describes a sensor."""

    value_fn: Callable[[CurtainTrack4Coordinator], int | None]


SENSORS: tuple[CurtainTrack4SensorDescription, ...] = (
    CurtainTrack4SensorDescription(
        key="battery",
        device_class=SensorDeviceClass.BATTERY,
        native_unit_of_measurement=PERCENTAGE,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda coordinator: coordinator.battery,
    ),
    CurtainTrack4SensorDescription(
        key="rssi",
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        state_class=SensorStateClass.MEASUREMENT,
        entity_category=EntityCategory.DIAGNOSTIC,
        value_fn=lambda coordinator: coordinator.rssi,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: CurtainTrack4ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the sensors."""
    coordinator = entry.runtime_data
    async_add_entities(CurtainTrack4Sensor(coordinator, description) for description in SENSORS)


class CurtainTrack4Sensor(CurtainTrack4Entity, SensorEntity):
    """A diagnostic sensor."""

    entity_description: CurtainTrack4SensorDescription

    def __init__(
        self,
        coordinator: CurtainTrack4Coordinator,
        description: CurtainTrack4SensorDescription,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, description.key)
        self.entity_description = description

    @property
    def native_value(self) -> int | None:
        """Return the value."""
        return self.entity_description.value_fn(self.coordinator)
