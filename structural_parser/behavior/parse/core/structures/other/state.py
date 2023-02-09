from __future__ import annotations

from typing import Any
from typing import Optional

import cython
from cython.dataclasses import dataclass
from cython.dataclasses import field

from structural_parser.behavior.parse.core.structures.other.result import Result
from structural_parser.utils.controlflowmanager import ControlFlowManager
from structural_parser.utils.nothing import Nothing


@cython.cclass
@dataclass(frozen=True)
class ParseArgs:
    value: Any
    tos: Any


@cython.cclass
@dataclass(frozen=True)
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
