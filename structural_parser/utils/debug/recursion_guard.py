"""
A recursion guard decorator that raises an error if the decorated function is called on the same arguments more than once within the same call stack.
"""

from __future__ import annotations

from functools import wraps
from typing import *


def recursion_guard(func: Callable[..., Any]) -> Callable[..., Any]:
    """
    A decorator that raises an error if the decorated function is called on the same arguments more than once within the same call stack.
    """

    @wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        if not hasattr(wrapper, "call_stack"):
            wrapper.call_stack = []

        key = (args, tuple(kwargs.items()))
        if key in wrapper.call_stack:
            raise RuntimeError(f"Recursion detected: {func.__qualname__}({args}, {kwargs})")

        wrapper.call_stack.append(key)
        try:
            return func(*args, **kwargs)
        finally:
            assert wrapper.call_stack[-1] == key
            wrapper.call_stack.pop()

    return wrapper
