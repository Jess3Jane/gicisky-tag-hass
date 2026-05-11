from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from PIL import ImageDraw

if TYPE_CHECKING:
    from .types import DrawingContext

from .colors import BLACK
from .registry import element_handler
from .types import ElementType

_LOGGER = logging.getLogger(__name__)


@element_handler(ElementType.LINE, requires=["x_start", "x_end"])
async def draw_line(ctx: "DrawingContext", element: dict) -> None:
    draw = ImageDraw.Draw(ctx.img)

    if "y_start" not in element:
        y_start = ctx.pos_y + element.get("y_padding", 0)
        y_end = y_start
    else:
        y_start = ctx.coords.parse_y(element["y_start"])
        y_end = ctx.coords.parse_y(element.get("y_end", y_start))

    fill = ctx.colors.resolve(element.get('fill', "black")) or BLACK
    width = element.get('width', 1)
    dashed = element.get('dashed', False)
    dash_length = element.get('dash_length', 5)
    space_length = element.get('space_length', 3)

    x_start = ctx.coords.parse_x(element["x_start"])
    x_end = ctx.coords.parse_x(element["x_end"])

    if dashed:
        draw_dashed_line(
            draw,
            (x_start, y_start),
            (x_end, y_end),
            dash_length,
            space_length,
            fill, width)
    else:
        draw.line(
            [(x_start, y_start), (x_end, y_end)],
            fill=fill,
            width=width
        )

    ctx.pos_y = max(y_start, y_end)


@element_handler(ElementType.RECTANGLE, requires=["x_start", "x_end", "y_start", "y_end"])
async def draw_rectangle(ctx: "DrawingContext", element: dict) -> None:
    draw = ImageDraw.Draw(ctx.img)

    x_start = ctx.coords.parse_x(element['x_start'])
    x_end = ctx.coords.parse_x(element['x_end'])
    y_start = ctx.coords.parse_y(element['y_start'])
    y_end = ctx.coords.parse_y(element['y_end'])

    rect_fill = ctx.colors.resolve(element.get('fill'))
    rect_outline = ctx.colors.resolve(element.get('outline', "black"))
    rect_width = element.get('width', 1)
    radius = element.get('radius', 10 if 'corners' in element else 0)
    corners = get_rounded_corners(
        element.get('corners', "all" if 'radius' in element else "")
    )

    draw.rounded_rectangle(
        (x_start, y_start, x_end, y_end),
        fill=rect_fill,
        outline=rect_outline,
        width=rect_width,
        radius=radius,
        corners=corners
    )

    ctx.pos_y = y_end


def draw_dashed_line(draw: ImageDraw.ImageDraw,
                      start: tuple[int, int],
                      end: tuple[int, int],
                      dash_length: int,
                      space_length: int,
                      fill: tuple[int, int, int, int] = BLACK,
                      width: int = 1,
                      ) -> None:
    x1, y1 = start
    x2, y2 = end

    dx = x2 - x1
    dy = y2 - y1
    line_length = (dx ** 2 + dy ** 2) ** 0.5

    if line_length == 0:
        return

    step_x = dx / line_length
    step_y = dy / line_length

    current_pos = 0.0

    while True:
        dash_end = current_pos + dash_length

        if dash_end >= line_length:
            dash_end = line_length
            segment_len = dash_end - current_pos

            segment_start_x = x1 + step_x * current_pos
            segment_start_y = y1 + step_y * current_pos
            segment_end_x = x1 + step_x * dash_end
            segment_end_y = y1 + step_y * dash_end

            draw.line(
                [(segment_start_x, segment_start_y), (segment_end_x, segment_end_y)],
                fill=fill,
                width=width
            )
            break
        else:
            segment_start_x = x1 + step_x * current_pos
            segment_start_y = y1 + step_y * current_pos
            segment_end_x = x1 + step_x * dash_end
            segment_end_y = y1 + step_y * dash_end

            draw.line(
                [(segment_start_x, segment_start_y), (segment_end_x, segment_end_y)],
                fill=fill,
                width=width
            )

            current_pos = dash_end

        space_end = current_pos + space_length
        if space_end >= line_length:
            break
        else:
            current_pos = space_end


def get_rounded_corners(corner_string: str) -> tuple[bool, bool, bool, bool]:
    if corner_string == "all":
        return True, True, True, True

    corners = corner_string.split(",")
    corner_map = {
        "top_left": 0,
        "top_right": 1,
        "bottom_right": 2,
        "bottom_left": 3
    }

    result = [False] * 4
    for corner in corners:
        corner = corner.strip()
        if corner in corner_map:
            result[corner_map[corner]] = True

    return result[0], result[1], result[2], result[3]
