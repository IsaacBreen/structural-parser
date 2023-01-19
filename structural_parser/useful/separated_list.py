from dataclasses import Field
from dataclasses import dataclass
from typing import Generic
from typing import TypeVar

from delegatefn import delegate

from structural_parser.structures.dataclasses import field

T = TypeVar("T")
Sep = TypeVar("Sep")


@delegate(field, ignore={"matcher", "converter"})
def sep_list(
    sep: Sep,
    value: T,
    **kwargs,
) -> Field:
    return field(
        matcher=tuple[value, list[tuple[sep, value]]],
        converter=lambda x: (x[0], *(y[1] for y in x[1])),
        **kwargs,
    )


@dataclass
class SepList(Generic[T, Sep]):
    first: T
    rest: list[tuple[Sep, T]]

    @property
    def values(self) -> list[T]:
        return [self.first, *(y[1] for y in self.rest)]
