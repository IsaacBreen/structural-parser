from __future__ import annotations

from typing import Any

from attrs import define
from attrs import field
from immutabledict import immutabledict

from structural_parser.structures.result import Result
from structural_parser.utils.nothing import Nothing
from structural_parser.utils.controlflowmanager import ControlFlowManager


@define(frozen=True)
class ParseArgs:
    value: Any
    tos: Any


@define(frozen=True, kw_only=True)
class State:
    skip: tuple[ParseArgs, ...] = field(default=())
    left_inject: immutabledict[ParseArgs, Result] = field(factory=immutabledict, converter=immutabledict)
    choice_instructions: tuple[int, ...] = field(default=())
    flow: ControlFlowManager = field(factory=ControlFlowManager)

    def replace(
        self,
        skip: tuple[ParseArgs, ...] = Nothing,
        left_inject: immutabledict[ParseArgs, Result] = Nothing,
        choice_instructions: tuple[int, ...] = Nothing,
        flow: ControlFlowManager = Nothing,
    ) -> State:
        return State(
            skip=skip if skip is not Nothing else self.skip,
            left_inject=left_inject if left_inject is not Nothing else self.left_inject,
            choice_instructions=choice_instructions if choice_instructions is not Nothing else self.choice_instructions,
            flow=flow if flow is not Nothing else self.flow,
        )
