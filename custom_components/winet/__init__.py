"""WiNET pellet stove integration."""
from datetime import timedelta
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.update_coordinator import (
    CoordinatorEntity, DataUpdateCoordinator, UpdateFailed)

from .api import WinetApi

DOMAIN = "winet"
PLATFORMS = [Platform.CLIMATE, Platform.SENSOR, Platform.NUMBER]
_LOGGER = logging.getLogger(__name__)

type WinetConfigEntry = ConfigEntry["WinetCoordinator"]


class WinetCoordinator(DataUpdateCoordinator[dict]):
    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=DOMAIN,
                         update_interval=timedelta(seconds=15))
        self.api = WinetApi(entry.data[CONF_HOST], async_get_clientsession(hass))
        self.device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)},
                                      name="Pellet Stove", manufacturer="WiNET")

    async def _async_update_data(self) -> dict:
        try:
            return await self.api.get_data()
        except Exception as err:  # aiohttp / timeout / bad JSON
            raise UpdateFailed(err) from err

    async def write(self, reg: int, value: int) -> None:
        await self.api.set_register(reg, value)
        await self.async_request_refresh()

    async def toggle(self) -> None:
        await self.api.toggle()
        await self.async_request_refresh()


class WinetEntity(CoordinatorEntity[WinetCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: WinetCoordinator, entry: ConfigEntry, key: str) -> None:
        super().__init__(coordinator)
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = coordinator.device_info


async def async_setup_entry(hass: HomeAssistant, entry: WinetConfigEntry) -> bool:
    coordinator = WinetCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: WinetConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
