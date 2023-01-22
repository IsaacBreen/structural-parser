from __future__ import annotations

from typing import Any

from attrs import define
from attrs import field
from immutabledict import immutabledict

from structural_parser.structures.result import Result
from structural_parser.utils.nothing import Nothing


@define(frozen=True)
class ParseArgs:
    value: Any
    tos: Any


@define(frozen=True)
class State:
    skip: tuple[ParseArgs, ...] = field(default=())
    left_inject: immutabledict[ParseArgs, Result] = field(factory=immutabledict, converter=immutabledict)
    choices_outcome_stack: tuple[int, ...] = field(default=())

    def replace(
        self,
        skip: tuple[ParseArgs, ...] = Nothing,
        left_inject: immutabledict[ParseArgs, Result] = Nothing,
        choices_outcome_stack: tuple[int, ...] = Nothing,
    ) -> State:
        return State(
            skip=skip if skip is not Nothing else self.skip,
            left_inject=left_inject if left_inject is not Nothing else self.left_inject,
            choices_outcome_stack=choices_outcome_stack if choices_outcome_stack is not Nothing else self.choices_outcome_stack,
        )
