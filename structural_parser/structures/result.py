from __future__ import annotations

from dataclasses import dataclass
from typing import Generic
from typing import TypeVar

from structural_parser.structures.string import String
from structural_parser.utils.nothing import Nothing

T = TypeVar("T")


@dataclass(frozen=True, slots=True)
class Result(Generic[T]):
    value: T
    leftover: str | String

    def replace(self, value: T = Nothing, leftover: str = Nothing) -> Result[T]:
        return Result(
            value=value if value is not Nothing else self.value,
            leftover=leftover if leftover is not Nothing else self.leftover,
        )
