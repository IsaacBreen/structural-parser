from __future__ import annotations

from dataclasses import dataclass
from typing import Generic

from structural_parser.structures.string import String
from structural_parser.utils.nothing import Nothing
from structural_parser.utils.typing import T


@dataclass(frozen=True, slots=True)
class Result(Generic[T]):
    value: T
    leftover: str | String
    choices_outcome_stack: tuple[int, ...] = ()

    def replace(self, value: T = Nothing, leftover: str = Nothing, choices_outcome_stack: tuple[int, ...] = Nothing) -> Result[T]:
        return Result(
            value=value if value is not Nothing else self.value,
            leftover=leftover if leftover is not Nothing else self.leftover,
            choices_outcome_stack=self.choices_outcome_stack if choices_outcome_stack is Nothing else choices_outcome_stack,
        )
