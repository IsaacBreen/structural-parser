"""
This module provides a decorator for caching the results of a generator. It is a drop-in replacement for `functools.lru_cache` that works with generators, allowing for improved performance and memory efficiency.
"""
from __future__ import annotations

import functools
import logging
from abc import abstractmethod
from collections import deque
from dataclasses import dataclass
from dataclasses import field
from types import TracebackType
from typing import *

_T_co = TypeVar("_T_co", covariant=True)
_T_contra = TypeVar("_T_contra", contravariant=True)
from structural_parser.utils.typing import T
from structural_parser.utils.typing import U
from structural_parser.utils.typing import V
from structural_parser.utils.typing import P

logger = logging.getLogger(__name__)


@dataclass(frozen=False)
class CachedGenerator(Generator[T, U, V]):
    generator: Generator[T, U, V] = field()
    yielded: list[T] = field(default_factory=list)
    _stopped: bool = field(default=False)

    def send(self, __value: _T_contra) -> _T_co:
        raise NotImplementedError

    @overload
    @abstractmethod
    def throw(
        self,
        __typ: Type[BaseException],
        __val: BaseException | object = ...,
        __tb: TracebackType | None = ..., ) -> _T_co:
        raise NotImplementedError

    @overload
    @abstractmethod
    def throw(
        self, __typ: BaseException, __val: None = ..., __tb: TracebackType | None = ...
    ) -> _T_co:
        raise NotImplementedError

    def throw(
        self,
        __typ: Type[BaseException],
        __val: BaseException | object = ...,
        __tb: TracebackType | None = ..., ) -> _T_co:
        raise NotImplementedError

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
    keyfn: Callable = lambda *args, **kwargs: (args, tuple(sorted(kwargs.items()))), ) -> Callable[
    [Callable[P, Generator[T, None, None]]], Callable[P, CachedGenerator[T]]]:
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

    def decorator(
        func: Callable[P, Generator[T, None, None]]
    ) -> Callable[P, CachedGenerator[T]]:
        cache = {}
        keys = deque()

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
