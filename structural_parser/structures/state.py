from __future__ import annotations

from typing import Any

from immutabledict import immutabledict

from attrs import define, field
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

    def __post_init__(self):
        hash(self.skip)
        hash(self.left_inject)

    def replace(
        self,
        skip: tuple[ParseArgs, ...] = Nothing,
        left_inject: dict[ParseArgs, Result] = Nothing,
    ) -> State:
        return State(
            skip=skip if skip is not Nothing else self.skip,
            left_inject=left_inject if left_inject is not Nothing else self.left_inject,
        )
