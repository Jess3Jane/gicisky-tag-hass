from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from PIL import ImageDraw, ImageFont

if TYPE_CHECKING:
    from .types import DrawingContext

from .registry import element_handler
from .types import ElementType

_LOGGER = logging.getLogger(__name__)


def _load_font(font_name: str, size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(font_name, size)
    except OSError:
        return ImageFont.load_default()


@element_handler(ElementType.TEXT, requires=["x", "value"])
async def draw_text(ctx: "DrawingContext", element: dict) -> None:
    draw = ImageDraw.Draw(ctx.img)
    draw.fontmode = "1"

    x = ctx.coords.parse_x(element['x'])
    if "y" not in element:
        y = ctx.pos_y + element.get('y_padding', 10)
    else:
        y = ctx.coords.parse_y(element['y'])

    size = ctx.coords.parse_size(element.get('size', 20), is_width=False)
    font_name = element.get('font', "DejaVuSans.ttf")
    font = await ctx.hass.async_add_executor_job(_load_font, font_name, size)

    align = element.get('align', "left")
    default_color = ctx.colors.resolve(element.get('color', "black"))
    anchor = element.get('anchor', 'lt')
    spacing = element.get('spacing', 5)
    stroke_width = element.get('stroke_width', 0)
    stroke_fill = ctx.colors.resolve(element.get('stroke_fill', 'white'))

    text = str(element['value'])
    max_width = element.get('max_width')

    final_text = text
    if max_width is not None:
        if element.get('truncate', False):
            if draw.textlength(text, font=font) > max_width:
                ellipsis = "..."
                truncated = text
                while truncated and draw.textlength(truncated + ellipsis, font=font) > max_width:
                    truncated = truncated[:-1]
                final_text = truncated + ellipsis
        else:
            words = text.split()
            lines = []
            current_line = []

            for word in words:
                test_line = ' '.join(current_line + [word])
                if not current_line or draw.textlength(test_line, font=font) <= max_width:
                    current_line.append(word)
                else:
                    lines.append(' '.join(current_line))
                    current_line = [word]

            if current_line:
                lines.append(' '.join(current_line))
            final_text = '\n'.join(lines)

    bbox = draw.textbbox(
        (x, y),
        final_text,
        font=font,
        anchor=anchor,
        spacing=spacing,
        align=align
    )
    draw.text(
        (x, y),
        final_text,
        fill=default_color,
        font=font,
        anchor=anchor,
        align=align,
        spacing=spacing,
        stroke_width=stroke_width,
        stroke_fill=stroke_fill
    )
    ctx.pos_y = bbox[3]
