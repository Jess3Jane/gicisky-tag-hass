from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from PIL import Image

from .colors import ColorResolver
from .coordinates import CoordinateParser
from .registry import get_all_handlers
from .types import DrawingContext, ElementType

if TYPE_CHECKING:
    from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)

SCREEN_WIDTH = 250
SCREEN_HEIGHT = 122


class ImageGen:
    def __init__(self, hass: "HomeAssistant", width: int = SCREEN_WIDTH, height: int = SCREEN_HEIGHT):
        self.hass = hass
        self.width = width
        self.height = height

    async def generate_image(
        self,
        payload: list[dict],
        background: str = "white",
        rotate: int = 0,
    ) -> Image.Image:
        img = Image.new("RGBA", (self.width, self.height), self._resolve_background(background))

        colors = ColorResolver()
        coords = CoordinateParser(self.width, self.height)

        ctx = DrawingContext(
            img=img,
            colors=colors,
            coords=coords,
            hass=self.hass,
            pos_y=0,
        )

        handlers = get_all_handlers()

        for element in payload:
            element_type_str = element.get("type")
            if not element_type_str:
                _LOGGER.warning("Element missing 'type' key: %s", element)
                continue

            try:
                element_type = ElementType(element_type_str)
            except ValueError:
                _LOGGER.warning("Unknown element type: %s", element_type_str)
                continue

            if element_type not in handlers:
                _LOGGER.warning("No handler registered for element type: %s", element_type)
                continue

            handler, _ = handlers[element_type]
            await handler(ctx, element)

        if rotate:
            img = img.rotate(-rotate, expand=True)

        return img

    def _resolve_background(self, background: str) -> tuple[int, int, int, int]:
        colors = ColorResolver()
        result = colors.resolve(background)
        return result if result else (255, 255, 255, 255)
