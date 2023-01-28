from __future__ import annotations

from dataclasses import dataclass
from typing import Generic

from structural_parser.structures.dataclasses import field
from structural_parser.structures.string import String
from structural_parser.utils.controlflowmanager import ControlFlowManager
from structural_parser.utils.debug.profile.hit import hits
from structural_parser.utils.nothing import Nothing
from structural_parser.utils.typing import T


@dataclass(frozen=True, slots=True, kw_only=True)
class Result(Generic[T]):
    value: T
    leftover: str | String
    added_or_popped_choice: bool = False
    flow: ControlFlowManager = field()

    def replace(
        self,
        value: T = Nothing,
        leftover: str = Nothing,
        added_or_popped_choice: bool = Nothing,
        flow: ControlFlowManager = Nothing,
    ) -> Result[T]:
        hits["Result.replace"] += 1
        return Result(
            value=value if value is not Nothing else self.value,
            leftover=leftover if leftover is not Nothing else self.leftover,
            added_or_popped_choice=self.added_or_popped_choice
            if added_or_popped_choice is Nothing
            else added_or_popped_choice,
            flow=flow if flow is not Nothing else self.flow,
        )

    def __hash__(self) -> int:
        return hash((type(self)))
