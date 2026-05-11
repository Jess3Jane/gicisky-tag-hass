from dataclasses import dataclass
from enum import Enum
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from PIL import Image
    from .colors import ColorResolver
    from .coordinates import CoordinateParser
    from homeassistant.core import HomeAssistant


class ElementType(str, Enum):
    TEXT = "text"
    LINE = "line"
    RECTANGLE = "rectangle"
    QRCODE = "qrcode"

    def __str__(self) -> str:
        return self.value


@dataclass
class TextSegment:
    text: str
    color: str
    start_x: int = 0


@dataclass
class DrawingContext:
    img: "Image.Image"
    colors: "ColorResolver"
    coords: "CoordinateParser"
    hass: "HomeAssistant"
    pos_y: int = 0
