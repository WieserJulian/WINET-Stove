"""Power level number."""
from homeassistant.components.number import NumberEntity, NumberMode

from . import WinetEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([WinetPower(entry.runtime_data, entry)])


class WinetPower(WinetEntity, NumberEntity):
    _attr_name = "Power level"
    _attr_native_min_value = 1
    _attr_native_max_value = 5
    _attr_native_step = 1
    _attr_mode = NumberMode.SLIDER

    def __init__(self, coordinator, entry):
        super().__init__(coordinator, entry, "power_level")

    @property
    def native_value(self):
        return self.coordinator.data.get("power_set")

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.write(51, int(value))
