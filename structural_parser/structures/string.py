from __future__ import annotations

from collections import UserString
from dataclasses import dataclass
from typing import Optional

from structural_parser.structures.dataclasses import field
from structural_parser.utils.nothing import Nothing


@dataclass(frozen=True)
class String(UserString):
    actual_string: str = field()
    index: int = field(default=0)
    stop: Optional[int] = field(default=None)
    indent_stack: tuple[int, ...] = field(default=(0,))

    def __post_init__(self):
        if self.index < 0:
            raise ValueError("Index cannot be negative.")
        if self.stop is not None and self.stop < 0:
            raise ValueError("Stop cannot be negative.")

    def replace(
        self,
        _string: str = Nothing,
        index: int = Nothing,
        stop: int = Nothing,
        indent_stack: tuple[int, ...] = Nothing,
    ) -> String:
        return String(
            actual_string=_string if _string is not Nothing else self.actual_string,
            index=index if index is not Nothing else self.index,
            stop=stop if stop is not Nothing else self.stop,
            indent_stack=indent_stack if indent_stack is not Nothing else self.indent_stack,
        )

    @property
    def data(self) -> str:
        return self.actual_string[self.index: self.stop]

    def __getitem__(self, item: int | slice) -> String:
        if isinstance(item, slice):
            if item.step is not None:
                raise ValueError("Cannot slice with a step.")
            if item.start is not None and item.start < 0:
                raise ValueError("Start cannot be negative.")
            if item.stop is not None and item.stop < 0:
                raise ValueError("Stop cannot be negative.")
            start = self.index + (item.start if item.start is not None else 0)
            stop = self.index + (item.stop if item.stop is not None else len(self.actual_string))
            if self.stop is not None:
                stop = min(stop, self.stop)
            return self.replace(
                index=start,
                stop=stop,
            )
        else:
            if item < 0:
                raise ValueError("Index cannot be negative.")
            index = self.index + item
            if self.stop is not None:
                index = min(index, self.stop)
            return self.replace(
                index=index,
                stop=index + 1,
            )

    def __len__(self) -> int:
        if self.stop is not None:
            return self.stop - self.index
        else:
            return len(self.actual_string) - self.index

    def __str__(self, *args, **kwargs) -> str:
        return self.data.__str__(*args, **kwargs)

    def startswith(self, prefix: str | tuple[str, ...], start: int | None = ..., end: int | None = ...) -> bool:
        return self.actual_string.startswith(prefix, self.index, self.stop)

    def __eq__(self, other: object) -> bool:
        if isinstance(other, str):
            return self.actual_string[self.index: self.stop] == other
        else:
            return super().__eq__(other)
