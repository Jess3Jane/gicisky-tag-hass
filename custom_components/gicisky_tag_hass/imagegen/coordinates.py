class CoordinateParser:
    def __init__(self, canvas_width: int, canvas_height: int):
        self.width = canvas_width
        self.height = canvas_height

    @staticmethod
    def _parse_dimension(value: str | int | float, total_dimension: int) -> int:
        if isinstance(value, (int, float)):
            return int(value)

        value = str(value).strip()
        if value.endswith('%'):
            try:
                percentage = float(value[:-1])
                return int((percentage / 100) * total_dimension)
            except ValueError:
                return 0
        try:
            return int(float(value))
        except ValueError:
            return 0

    def parse_x(self, value: str | int | float) -> int:
        return self._parse_dimension(value, self.width)

    def parse_y(self, value: str | int | float) -> int:
        return self._parse_dimension(value, self.height)

    def parse_size(self, value: str | int | float, is_width: bool = True) -> int:
        return self._parse_dimension(value, self.width if is_width else self.height)

    def parse_coordinates(self, element: dict, prefix: str = '') -> tuple[int, int]:
        x_key = f"{prefix}x"
        y_key = f"{prefix}y"

        x = self.parse_x(element.get(x_key, 0))
        y = self.parse_y(element.get(y_key, 0))

        return x, y
