from typing import Any, Callable, get_origin


class CheckFunctions:
    @staticmethod
    def instanceof(cls: type) -> Callable[[Any], bool]:
        return lambda obj: isinstance(obj, get_origin(cls) or cls)

    @staticmethod
    def equals(obj: Any) -> Callable[[Any], bool]:
        return lambda other: obj == other
