from __future__ import annotations

from typing import Any
from typing import Optional

from attrs import define
from attrs import field

from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.funcresult import err
from structural_parser.structures.funcresult import ok
from structural_parser.structures.result import Result
from structural_parser.utils.controlflowmanager import ControlFlowManager
from structural_parser.utils.debug.profile.hit import hits
from structural_parser.utils.nothing import Nothing


@define(frozen=True, slots=True)
class ParseArgs:
    value: Any
    tos: Any


@define(frozen=True, kw_only=True, slots=True)
class State:
    skip: tuple[ParseArgs, ...] = field(default=())
    left_inject: Optional[tuple[ParseArgs, Result]] = field(default=None)
    # flow: ControlFlowManager = field(factory=ControlFlowManager)
    flow: ControlFlowManager = field()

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
