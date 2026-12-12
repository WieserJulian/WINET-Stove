"""Sensors."""
from homeassistant.components.sensor import (
    SensorDeviceClass, SensorEntity, SensorEntityDescription, SensorStateClass)
from homeassistant.const import UnitOfTemperature

from . import WinetEntity

_T = dict(device_class=SensorDeviceClass.TEMPERATURE,
          native_unit_of_measurement=UnitOfTemperature.CELSIUS,
          state_class=SensorStateClass.MEASUREMENT)
SENSORS = (
    SensorEntityDescription(key="status_name", name="Status"),
    SensorEntityDescription(key="alarm", name="Alarm code"),
    SensorEntityDescription(key="room_temp", name="Room temperature", **_T),
)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(WinetSensor(entry.runtime_data, entry, d) for d in SENSORS)


class WinetSensor(WinetEntity, SensorEntity):
    def __init__(self, coordinator, entry, description):
        super().__init__(coordinator, entry, description.key)
        self.entity_description = description

    @property
    def native_value(self):
        return self.coordinator.data.get(self.entity_description.key)
