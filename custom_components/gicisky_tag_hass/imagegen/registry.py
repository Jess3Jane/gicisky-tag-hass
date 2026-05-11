from __future__ import annotations

from functools import wraps
from typing import Callable, TYPE_CHECKING

if TYPE_CHECKING:
    from .types import ElementType, DrawingContext

_handlers: dict["ElementType", tuple[Callable, list[str]]] = {}


def element_handler(element_type: "ElementType", requires: list[str] | None = None):
    def decorator(func):
        @wraps(func)
        async def wrapper(ctx: "DrawingContext", element: dict) -> None:
            if requires:
                missing = [key for key in requires if key not in element]
                if missing:
                    raise ValueError(
                        f"{element_type.value} requires: {', '.join(missing)}"
                    )
            return await func(ctx, element)

        _handlers[element_type] = (wrapper, requires or [])
        return wrapper

    return decorator


def get_all_handlers() -> dict["ElementType", tuple[Callable, list[str]]]:
    return _handlers
