from __future__ import annotations

from typing import Any


def singleton(name: str) -> tuple[Any, type]:
    """
    Returns a singleton object and its type.

    :param name: The name of the singleton.
    :return: A singleton object and its type.
    """
    cls = type(name, (), {})
    obj = cls()
    cls.__new__ = staticmethod(lambda cls: obj)  # type: ignore
    try:
        del cls.__init__  # type: ignore
    except AttributeError:
        pass
    return obj, cls
