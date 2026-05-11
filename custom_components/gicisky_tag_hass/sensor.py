import logging

from homeassistant.components.sensor import (
    SensorEntity,
    SensorStateClass,
    SensorDeviceClass,
)
from homeassistant.core import HomeAssistant
from homeassistant.const import UnitOfElectricPotential
from homeassistant.helpers.entity import EntityCategory

from .const import DOMAIN
from .entity import GiciskyTagEntity

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass, entry, async_add_entities):
    data = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([GiciskyTagBattery(hass, data["address"], data["name"])])


class GiciskyTagBattery(SensorEntity, GiciskyTagEntity):
    _attr_name = "Battery voltage"
    _attr_native_unit_of_measurement = UnitOfElectricPotential.VOLT
    _attr_device_class = SensorDeviceClass.VOLTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_force_update = True

    @property
    def unique_id(self) -> str:
        return f"{DOMAIN}_{self._mac}_battery_voltage"

    @property
    def native_value(self) -> float | None:
        if self._info is None:
            return None
        return self._info.battery_voltage
