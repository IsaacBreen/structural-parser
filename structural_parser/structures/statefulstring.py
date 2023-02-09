from __future__ import annotations

from collections import UserString
from structural_parser.structures.dataclasses import dataclass
from typing import Optional

from cachetools import LRUCache
from cachetools import cached

from structural_parser.structures.dataclasses import field
from structural_parser.utils.nothing import Nothing



@dataclass(frozen=True)
class StatefulString(UserString):
    actual_string: str = field()
    start: int = field(default=0)
    stop: Optional[int] = field(default=None)
    indent_stack: tuple[int, ...] = field(default=(0,))

    def __post_init__(self):
        if self.start < 0:
            raise ValueError("Index cannot be negative.")
        if self.stop is not None and self.stop < 0:
            raise ValueError("Stop cannot be negative.")

    def replace(
        self,
        _string: str = Nothing,
        index: int = Nothing,
        stop: int = Nothing,
        indent_stack: tuple[int, ...] = Nothing,
    ) -> StatefulString:
        return StatefulString(
            actual_string=_string if _string is not Nothing else self.actual_string,
            start=index if index is not Nothing else self.start,
            stop=stop if stop is not Nothing else self.stop,
            indent_stack=indent_stack if indent_stack is not Nothing else self.indent_stack,
        )

    @property
    def bounds(self) -> tuple[int, int]:
        """
        Compute the bounds of the string, returning two positive integers.
        """
        start = self.start
        stop = self.stop if self.stop is not None else len(self.actual_string)
        return start, stop

    @property
    @cached(cache=LRUCache(maxsize=1024), key=lambda self: (self.actual_string, self.start, self.stop))
    def data(self) -> str:
        return self.actual_string[self.start : self.stop]

    def __getitem__(self, item: int | slice) -> StatefulString:
        if isinstance(item, slice):
            if item.step is not None:
                raise ValueError("Cannot slice with a step.")
            if item.start is not None and item.start < 0:
                raise ValueError("Start cannot be negative.")
            if item.stop is not None and item.stop < 0:
                raise ValueError("Stop cannot be negative.")
            start = self.start + (item.start if item.start is not None else 0)
            stop = self.start + (item.stop if item.stop is not None else len(self.actual_string))
            if self.stop is not None:
                stop = min(stop, self.stop)
            return self.replace(
                index=start,
                stop=stop,
            )
        else:
            if item < 0:
                raise ValueError("Index cannot be negative.")
            index = self.start + item
            if self.stop is not None:
                index = min(index, self.stop)
            return self.replace(
                index=index,
                stop=index + 1,
            )

    def __len__(self) -> int:
        if self.stop is not None:
            return self.stop - self.start
        else:
            return len(self.actual_string) - self.start

    def __str__(self, *args, **kwargs) -> str:
        return self.data

    def startswith(
        self,
        prefix: str | tuple[str, ...],
        start: int | None = ...,
        end: int | None = ...,
    ) -> bool:
        return self.actual_string.startswith(prefix, self.start, self.stop)

    def __eq__(self, other: object) -> bool:
        if isinstance(other, str):
            return self.actual_string[self.start: self.stop] == other
        elif isinstance(other, StatefulString):
            if self.actual_string is other.actual_string:
                return self.bounds == other.bounds
            else:
                return self.actual_string[self.start: self.stop] == other.actual_string[other.start: other.stop]
        else:
            return False

    def __req__(self, other: object) -> bool:
        return self.__eq__(other)

    def __hash__(self) -> int:
        return hash((self.actual_string, self.start, self.stop))

    def minimal(self) -> str:
        return str(self)