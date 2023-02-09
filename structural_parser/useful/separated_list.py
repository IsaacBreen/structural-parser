from __future__ import annotations

from dataclasses import Field
from typing import Generic
from typing import TypeVar

from delegatefn import delegate

from structural_parser.structures.dataclasses import dataclass
from structural_parser.structures.dataclasses import field
from structural_parser.utils.typing import T

Sep = TypeVar("Sep")


@delegate(field, ignore={"matcher", "converter"})
def sep_list(
    sep: Sep,
    value: T,
    **kwargs,
) -> Field:
    return field(
        matcher=tuple[value, tuple[tuple[sep, value]], ...],
        converter=lambda x: (x[0], *(y[1] for y in x[1])),
        **kwargs,
    )


@dataclass(frozen=True)
class SepList(Generic[T, Sep]):
    first: T
    rest: tuple[tuple[Sep, T], ...]

    @property
    def values(self) -> list[T]:
        return [self.first, *(y[1] for y in self.rest)]

    def __post_init__(self):
        if not isinstance(self.rest, tuple):
            raise TypeError("rest must be a tuple")
