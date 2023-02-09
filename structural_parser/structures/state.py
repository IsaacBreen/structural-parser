from __future__ import annotations

from structural_parser.structures.dataclasses import dataclass
from dataclasses import field
from typing import Any
from typing import Optional

from structural_parser.structures.result import Result
from structural_parser.utils.controlflowmanager import ControlFlowManager
from structural_parser.utils.debug.profile.hit import hits
from structural_parser.utils.nothing import Nothing


@dataclass(frozen=True)
class ParseArgs:
    value: Any
    tos: Any


@dataclass(frozen=True, kw_only=True)
class State:
    flow: ControlFlowManager = field()
    skip: tuple[ParseArgs, ...] = field(default=())
    left_inject: Optional[tuple[ParseArgs, Result]] = field(default=None)

    def replace(
        self,
        skip: tuple[ParseArgs, ...] = Nothing,
        left_inject: Optional[tuple[ParseArgs, Result]] = Nothing,
        flow: ControlFlowManager = Nothing,
    ) -> State:
        hits["State.replace"] += 1
        return State(
            skip=skip if skip is not Nothing else self.skip,
            left_inject=left_inject if left_inject is not Nothing else self.left_inject,
            flow=flow if flow is not Nothing else self.flow,
        )
