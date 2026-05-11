import voluptuous as vol

from homeassistant import config_entries
from homeassistant.components.bluetooth import (
    BluetoothServiceInfoBleak,
    async_discovered_service_info,
)

from .const import DOMAIN, MANUFACTURER_ID


class GiciskyTagConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self):
        self._discovery_info: BluetoothServiceInfoBleak | None = None

    async def async_step_bluetooth(self, discovery_info: BluetoothServiceInfoBleak):
        await self.async_set_unique_id(discovery_info.address)
        self._abort_if_unique_id_configured()
        self._discovery_info = discovery_info
        return await self.async_step_confirm()

    async def async_step_user(self, user_input=None):
        valid_devices = [
            info
            for info in async_discovered_service_info(self.hass)
            if MANUFACTURER_ID in info.manufacturer_data
        ]

        if user_input is not None:
            self._discovery_info = next(
                (d for d in valid_devices if d.address == user_input["address"]),
                None,
            )
            if self._discovery_info:
                await self.async_set_unique_id(
                    self._discovery_info.address, raise_on_progress=False
                )
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=self._discovery_info.name,
                    data={"mac_address": self._discovery_info.address},
                )
            return self.async_show_form(
                step_id="user",
                data_schema=self._user_schema(valid_devices),
                errors={"base": "device_not_found"},
            )

        if not valid_devices:
            return self.async_abort(reason="no_devices_found")

        return self.async_show_form(
            step_id="user",
            data_schema=self._user_schema(valid_devices),
        )

    async def async_step_confirm(self, user_input=None):
        assert self._discovery_info is not None

        if user_input is not None:
            return self.async_create_entry(
                title=user_input["name"],
                data={"mac_address": self._discovery_info.address},
            )

        self.context["title_placeholders"] = {"name": self._discovery_info.name}

        return self.async_show_form(
            step_id="confirm",
            description_placeholders={"name": self._discovery_info.name},
            data_schema=vol.Schema(
                {vol.Required("name", default=self._discovery_info.name): str}
            ),
        )

    @staticmethod
    def _user_schema(devices: list[BluetoothServiceInfoBleak]) -> vol.Schema:
        options = {d.address: f"{d.name} ({d.address})" for d in devices}
        return vol.Schema({vol.Required("address"): vol.In(options)})
