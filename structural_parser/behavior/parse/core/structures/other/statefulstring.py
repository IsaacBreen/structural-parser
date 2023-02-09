from __future__ import annotations

from collections import UserString
from dataclasses import replace
from typing import Optional

import cython
from cython.dataclasses import dataclass
from cython.dataclasses import field


def resolve_slice(s: slice, length: int) -> tuple[int, int]:
    start = s.start if s.start is not None else 0
    stop = s.stop if s.stop is not None else length
    if start < 0:
        start = length + start
    if stop < 0:
        stop = length + stop
    return start, stop


@cython.cclass
@dataclass(frozen=False)
class StatefulString(UserString):
    value: str = field()
    start: int = field(default=0)
    stop: Optional[int] = field(default=None)
    indent_stack: tuple[int, ...] = field(default=(0,))

    def __post_init__(self):
        if self.stop is None:
            self.stop = len(self.value)
        assert isinstance(self.value, str)
        assert isinstance(self.start, int)
        assert isinstance(self.stop, int)
        assert isinstance(self.indent_stack, tuple)
        assert all(isinstance(x, int) for x in self.indent_stack)
        assert 0 <= self.start <= self.stop <= len(self.value)

    @property
    def data(self):
        return self.value[self.start: self.stop]

    def minimal(self):
        return str(self)

    def __getitem__(self, key):
        if isinstance(key, slice):
            start, stop = resolve_slice(key, len(self))
            return replace(
                self,
                value=self.value,
                start=self.start + start,
                stop=self.start + stop,
                indent_stack=self.indent_stack
            )
        else:
            return self.data[key]

    def __len__(self):
        return self.stop - self.start

    def startswith(self, prefix: str | tuple[str, ...], start: int | None = ..., end: int | None = ...) -> bool:
        return self.value.startswith(prefix, self.start, self.stop)
