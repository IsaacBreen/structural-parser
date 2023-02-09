from __future__ import annotations

import textwrap
from structural_parser.structures.dataclasses import dataclass
from typing import Generic

from structural_parser.structures.dataclasses import field
from structural_parser.structures.statefulstring import StatefulString
from structural_parser.utils.controlflowmanager import ControlFlowManager
from structural_parser.utils.debug.profile.hit import hits
from structural_parser.utils.nothing import Nothing
from structural_parser.utils.typing import T


@dataclass(frozen=True, slots=True, kw_only=True)
class Result(Generic[T]):
    value: T = field()
    leftover: str | StatefulString = field()
    flow: ControlFlowManager = field()

    def replace(
        self,
        value: T = Nothing,
        leftover: str | StatefulString = Nothing,
        flow: ControlFlowManager = Nothing,
    ) -> Result[T]:
        hits["Result.replace"] += 1
        return Result(
            value=value if value is not Nothing else self.value,
            leftover=leftover if leftover is not Nothing else self.leftover,
            flow=flow if flow is not Nothing else self.flow,
        )

    def __hash__(self) -> int:
        return hash((type(self)))

    def __repr__ (self) -> str:
        value = textwrap.shorten(repr(self.value), width=200, placeholder="...")
        leftover = textwrap.shorten(repr(self.leftover), width=200, placeholder="...")
        return f"Result({value}, {leftover}, {self.flow})"