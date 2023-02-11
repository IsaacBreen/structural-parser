from __future__ import annotations

import textwrap
from dataclasses import dataclass
from dataclasses import field
from typing import Generic

from structural_parser.behavior.parse.core.structures.other.postponed_init import PostponedInit
from structural_parser.behavior.parse.core.structures.other.statefulstring import StatefulString
from structural_parser.utils.controlflowmanager import ControlFlowManager
from structural_parser.utils.nothing import Nothing
from structural_parser.utils.typing import T


@dataclass(frozen=False)
class Result(Generic[T]):
    value: T = field()
    leftover: str | StatefulString = field()
    flow: ControlFlowManager = field()

    def __post_init__(self) -> None:
        assert isinstance(self.leftover, (str, StatefulString))
        assert isinstance(self.flow, ControlFlowManager)

    def replace(
        self,
        value: T = Nothing,
        leftover: str | StatefulString = Nothing,
        flow: ControlFlowManager = Nothing,
    ) -> Result[T]:
        return Result(
            value=value if value is not Nothing else self.value,
            leftover=leftover if leftover is not Nothing else self.leftover,
            flow=flow if flow is not Nothing else self.flow,
        )

    def __repr__(self) -> str:
        value = textwrap.shorten(repr(self.value), width=200, placeholder="...")
        leftover = textwrap.shorten(repr(self.leftover), width=200, placeholder="...")
        return f"Result({value}, {leftover}, {self.flow})"
