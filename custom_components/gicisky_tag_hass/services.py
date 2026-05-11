import base64
import io
import logging
import urllib.parse
from pathlib import Path

from PIL import Image

from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import ServiceValidationError

from .ble_writer import BleWriter
from .const import DOMAIN
from .encoder import Dither, encode_image
from .imagegen.core import ImageGen

_LOGGER = logging.getLogger(__name__)


async def async_register_services(hass: HomeAssistant) -> None:
    hass.services.async_register(DOMAIN, "draw_custom", _draw_custom(hass))
    hass.services.async_register(DOMAIN, "write_image", _write_image(hass))


def _require_mac(call: ServiceCall) -> str:
    mac = call.data.get("mac_address")
    if not mac:
        raise ServiceValidationError("mac_address is required")
    return mac


def _parse_dither(call: ServiceCall) -> Dither:
    try:
        return Dither(call.data.get("dither", "none"))
    except ValueError as e:
        raise ServiceValidationError(str(e)) from e


def _draw_custom(hass: HomeAssistant):
    async def handler(call: ServiceCall) -> None:
        mac = _require_mac(call)

        payload = call.data.get("payload", [])
        if payload and isinstance(payload[0], list):
            payload = payload[0]
        if not payload:
            raise ServiceValidationError("payload is required")

        img = await ImageGen(hass).generate_image(
            payload=payload,
            background=call.data.get("background", "white"),
            rotate=call.data.get("rotate", 0),
        )

        image_data = await hass.async_add_executor_job(
            encode_image, img, _parse_dither(call)
        )

        await BleWriter(hass, mac).write_image(image_data)

    return handler


def _write_image(hass: HomeAssistant):
    async def handler(call: ServiceCall) -> None:
        mac = _require_mac(call)

        image_path = call.data.get("image_path")
        image_data_uri = call.data.get("image_data")
        if not image_path and not image_data_uri:
            raise ServiceValidationError(
                "Either image_path or image_data is required"
            )

        if image_path:
            if not hass.config.is_allowed_path(image_path):
                raise ServiceValidationError(f"Path not allowed: {image_path}")
            path = Path(image_path)
            if not path.exists():
                raise ServiceValidationError(f"File not found: {image_path}")
            img = await hass.async_add_executor_job(Image.open, path)
        else:
            try:
                img = Image.open(io.BytesIO(_decode_data_uri(image_data_uri)))
            except Exception as e:
                raise ServiceValidationError(
                    f"Failed to decode image data: {e}"
                ) from e

        rotate = call.data.get("rotate", 0)
        if rotate:
            img = img.rotate(-rotate, expand=True)
        img = img.convert("RGB")

        encoded = await hass.async_add_executor_job(
            encode_image, img, _parse_dither(call)
        )
        await BleWriter(hass, mac).write_image(encoded)

    return handler


def _decode_data_uri(value: str) -> bytes:
    if value.startswith("data:"):
        header, encoded = value.split(",", 1)
        if ";base64" in header:
            return base64.b64decode(encoded)
        return urllib.parse.unquote_to_bytes(encoded)
    return base64.b64decode(value)
