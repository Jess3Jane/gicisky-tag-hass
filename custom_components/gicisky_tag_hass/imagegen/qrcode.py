from __future__ import annotations

import logging
from typing import TYPE_CHECKING

import qrcode
from PIL import Image

if TYPE_CHECKING:
    from .types import DrawingContext

from .registry import element_handler
from .types import ElementType

_LOGGER = logging.getLogger(__name__)


@element_handler(ElementType.QRCODE, requires=["x", "y", "data"])
async def draw_qrcode(ctx: "DrawingContext", element: dict) -> None:
    x = ctx.coords.parse_x(element['x'])
    y = ctx.coords.parse_y(element['y'])

    color = ctx.colors.resolve(element.get('color', "black"))
    bgcolor = ctx.colors.resolve(element.get('bgcolor', "white"))
    border = element.get('border', 1)
    boxsize = element.get('boxsize', 2)

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=boxsize,
        border=border,
    )

    qr.add_data(element['data'])
    qr.make(fit=True)

    qr_img = qr.make_image(fill_color=color[:3], back_color=bgcolor[:3])
    qr_img = qr_img.convert("RGBA")

    position = (x, y)
    ctx.img.paste(qr_img, position, qr_img)

    ctx.pos_y = y + qr_img.height
