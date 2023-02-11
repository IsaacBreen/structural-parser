from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field
from typing import Any
from typing import Optional

from structural_parser.behavior.parse.core.structures.other.result import Result
from structural_parser.utils.controlflowmanager import ControlFlowManager
from structural_parser.utils.nothing import Nothing


@dataclass(frozen=False)
class ParseArgs:
    value: Any
    tos: Any


@dataclass(frozen=False)
class State:
    flow: ControlFlowManager = field()
    skip: tuple[ParseArgs, ...] = field(default=())
    left_inject: Optional[tuple[ParseArgs, Result]] = field(default=None)

    def replace(
        self,
        flow: Optional[ControlFlowManager] = Nothing,
        skip: Optional[tuple[ParseArgs, ...]] = Nothing,
        left_inject: Optional[tuple[ParseArgs, Result]] | type[Nothing] = Nothing,
    ) -> State:
        return State(
            skip=skip if skip is not Nothing else self.skip,
            left_inject=left_inject if left_inject is not Nothing else self.left_inject,
            flow=flow if flow is not Nothing else self.flow,
        )
