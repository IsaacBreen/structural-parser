"""
This module provides a decorator for caching the results of a generator. It is a drop-in replacement for `functools.lru_cache` that works with generators, allowing for improved performance and memory efficiency.
"""

import functools
import logging
from collections import deque
from typing import *

from attrs import field
from tinyparse.utils.class_constructs import define

T = TypeVar("T")

logger = logging.getLogger(__name__)


@define
class CachedGenerator:
    generator: Generator[T, None, None] = field()
    yielded: list[T] = field(factory=list)
    _stopped: bool = field(default=False)

    def __iter__(self) -> Iterator[T]:
        i = 0
        while True:
            if i < len(self.yielded):
                yield self.yielded[i]
            elif self._stopped:
                break
            else:
                try:
                    result = next(self.generator)
                except StopIteration:
                    break
                self.yielded.append(result)
                yield result
            i += 1


def lru_cache_generator(
    # Maximum number of items to cache.
    maxsize: int = 256,
    # A function that determines, based on the arguments, whether to cache the results.
    condition: Callable[[T], bool] = lambda *args, **kwargs: True,
    # A function that determines the key to use for caching the results.
    keyfn: Callable = lambda *args, **kwargs: (args, tuple(sorted(kwargs.items()))),
) -> Callable[[Callable[[T], Iterable[T]]], Callable[[T], Iterable[T]]]:
    """
    Cache the results of a generator.

    This is a drop-in replacement for `functools.lru_cache` that works with generators, allowing for improved performance and memory efficiency.

    Args:
        maxsize: Maximum number of items to cache.
        condition: A function that determines, based on the arguments, whether to cache the results.
        keyfn: A function that determines the key to use for caching the results.

    Returns:
        A decorator that caches the results of a generator.
    """

    def decorator(func: Callable[[T], Iterable[T]]) -> Callable[[T], Iterable[T]]:
        cache = {}
        keys = deque()

        @functools.wraps(func)
        def hit_dummy(*args, **kwargs):
            pass

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            if not condition(*args, **kwargs):
                yield from func(*args, **kwargs)
            else:
                key = keyfn(*args, **kwargs)
                if key not in cache:
                    if len(keys) + 1 > maxsize:
                        del cache[keys.popleft()]
                    cache[key] = CachedGenerator(func(*args, **kwargs))
                    keys.append(key)
                yield from cache[key]

        return wrapper

    return decorator
