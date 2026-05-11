WHITE = (255, 255, 255, 255)
BLACK = (0, 0, 0, 255)
RED = (255, 0, 0, 255)


class ColorResolver:
    def __init__(self, accent_color: str = "red"):
        self.accent_color = accent_color

    def resolve(self, color: str | None) -> tuple[int, int, int, int] | None:
        if color is None:
            return None

        color_str = str(color).lower()

        if color_str.startswith('#'):
            return self._parse_hex(color_str[1:])

        return self._resolve_named(color_str)

    @staticmethod
    def _parse_hex(hex_val: str) -> tuple[int, int, int, int]:
        if len(hex_val) == 3:
            r = int(hex_val[0] * 2, 16)
            g = int(hex_val[1] * 2, 16)
            b = int(hex_val[2] * 2, 16)
        elif len(hex_val) == 6:
            r = int(hex_val[0:2], 16)
            g = int(hex_val[2:4], 16)
            b = int(hex_val[4:6], 16)
        else:
            return WHITE
        return r, g, b, 255

    def _resolve_named(self, color_str: str) -> tuple[int, int, int, int]:
        if color_str in ("black", "b"):
            return BLACK
        if color_str in ("white", "w"):
            return WHITE
        if color_str in ("accent", "a", "red", "r"):
            return RED
        return WHITE
