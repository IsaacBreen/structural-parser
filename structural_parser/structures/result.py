from __future__ import annotations

from dataclasses import dataclass
from typing import Generic

from structural_parser.structures.dataclasses import field
from structural_parser.structures.string import String
from structural_parser.utils.controlflowmanager import ControlFlowManager
from structural_parser.utils.nothing import Nothing
from structural_parser.utils.typing import T


@dataclass(frozen=True, slots=True, kw_only=True)
class Result(Generic[T]):
    value: T
    leftover: str | String
    leftover_choice_instructions: tuple[int, ...] = ()
    choice_record: tuple[int, ...] = ()
    added_or_popped_choice: bool = False
    flow: ControlFlowManager = field()

    def replace(
        self,
        value: T = Nothing,
        leftover: str = Nothing,
        leftover_choice_instructions: tuple[int, ...] = Nothing,
        choice_record: tuple[int, ...] = Nothing,
        added_or_popped_choice: bool = Nothing,
        flow: ControlFlowManager = Nothing,
    ) -> Result[T]:
        return Result(
            value=value if value is not Nothing else self.value,
            leftover=leftover if leftover is not Nothing else self.leftover,
            leftover_choice_instructions=self.leftover_choice_instructions
            if leftover_choice_instructions is Nothing
            else leftover_choice_instructions,
            choice_record=self.choice_record if choice_record is Nothing else choice_record,
            added_or_popped_choice=self.added_or_popped_choice
            if added_or_popped_choice is Nothing
            else added_or_popped_choice,
            flow=flow if flow is not Nothing else self.flow,
        )
