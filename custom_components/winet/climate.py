"""Climate entity."""
from homeassistant.components.climate import (
    ClimateEntity, ClimateEntityFeature, HVACAction, HVACMode)
from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature

from . import WinetEntity

ON_STATES = (1, 2, 3, 4, 5, 7)  # states where a toggle turns the stove off


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([WinetClimate(entry.runtime_data, entry)])


class WinetClimate(WinetEntity, ClimateEntity):
    _attr_name = None
    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_hvac_modes = [HVACMode.OFF, HVACMode.HEAT]
    _attr_supported_features = (ClimateEntityFeature.TARGET_TEMPERATURE
                                | ClimateEntityFeature.TURN_ON
                                | ClimateEntityFeature.TURN_OFF)
    _attr_min_temp = 7
    _attr_max_temp = 40
    _attr_target_temperature_step = 1

    def __init__(self, coordinator, entry):
        super().__init__(coordinator, entry, "climate")

    @property
    def _status(self):
        return self.coordinator.data.get("status")

    @property
    def hvac_mode(self):
        return HVACMode.OFF if self._status == 0 else HVACMode.HEAT

    @property
    def hvac_action(self):
        s = self._status
        if s == 0:
            return HVACAction.OFF
        return HVACAction.IDLE if s in (6, 7) else HVACAction.HEATING

    @property
    def current_temperature(self):
        return self.coordinator.data.get("room_temp")

    @property
    def target_temperature(self):
        return self.coordinator.data.get("setpoint")

    async def async_set_temperature(self, **kwargs):
        if (t := kwargs.get(ATTR_TEMPERATURE)) is not None:
            await self.coordinator.write(50, int(round(t)))

    async def async_turn_on(self):
        if self._status == 0:
            await self.coordinator.toggle()

    async def async_turn_off(self):
        if self._status in ON_STATES:
            await self.coordinator.toggle()

    async def async_set_hvac_mode(self, hvac_mode):
        if hvac_mode == HVACMode.OFF:
            await self.async_turn_off()
        else:
            await self.async_turn_on()
