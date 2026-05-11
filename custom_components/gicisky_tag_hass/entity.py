import logging

from homeassistant.helpers.entity import DeviceInfo, Entity
from homeassistant.components.bluetooth import (
    async_register_callback,
    BluetoothScanningMode,
    BluetoothServiceInfoBleak,
    BluetoothChange,
    async_last_service_info,
    async_address_present,
)
from homeassistant.core import HomeAssistant, callback

from .const import MANUFACTURER_ID, DOMAIN
from .tag_metadata import TagInfo

_LOGGER = logging.getLogger(__name__)


class GiciskyTagEntity(Entity):
    _attr_should_poll = True

    def __init__(self, hass: HomeAssistant, mac: str, name: str) -> None:
        self.hass = hass
        self._mac = mac
        self._name = name
        self._info: TagInfo | None = None
        self._cancel_callback = None

    @property
    def device_info(self) -> DeviceInfo:
        params: dict = {
            "identifiers": {(DOMAIN, self._mac)},
            "name": self._name,
            "serial_number": self._mac,
            "manufacturer": "Gicisky/PickSmart",
        }
        if self._info is not None:
            params["sw_version"] = f"{self._info.software_version:02x}"
            params["hw_version"] = f"{self._info.hardware_version:02x}"
        return DeviceInfo(**params)

    @property
    def available(self) -> bool:
        return async_address_present(self.hass, self._mac)

    async def async_added_to_hass(self) -> None:
        last_info = async_last_service_info(self.hass, self._mac, connectable=True)
        if last_info:
            self._update_from_advertisement(last_info)

        self._cancel_callback = async_register_callback(
            self.hass,
            self._callback,
            {"address": self._mac},
            BluetoothScanningMode.PASSIVE,
        )

    async def async_update(self) -> None:
        info = async_last_service_info(self.hass, self._mac, connectable=True)
        if info:
            self._update_from_advertisement(info)

    async def async_will_remove_from_hass(self) -> None:
        if self._cancel_callback:
            self._cancel_callback()
            self._cancel_callback = None

    @callback
    def _callback(
        self, service_info: BluetoothServiceInfoBleak, change: BluetoothChange
    ) -> None:
        _LOGGER.debug("adv from %s rssi=%s", service_info.address, service_info.rssi)
        if self._update_from_advertisement(service_info):
            self.async_write_ha_state()

    def _update_from_advertisement(
        self, service_info: BluetoothServiceInfoBleak
    ) -> bool:
        man_data = service_info.manufacturer_data.get(MANUFACTURER_ID)
        if man_data is None:
            return False
        self._info = TagInfo(self._mac, man_data)
        return True
