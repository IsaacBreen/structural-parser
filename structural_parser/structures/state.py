from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any
from typing import Literal
from typing import Optional

from structural_parser.structures.dataclasses import field
from structural_parser.structures.result import Result
from structural_parser.utils.nothing import Nothing
from structural_parser.utils.nothing import NothingType


@dataclass(frozen=True)
class ParseArgs:
    value: Any
    tos: Any


@dataclass(frozen=True)
class State:
    skip: tuple[ParseArgs, ...] = field(default=())
    left_inject: dict[ParseArgs, Result] = field(default_factory=dict)

    def replace(
        self,
        skip: tuple[ParseArgs, ...] = Nothing,
        left_inject: dict[ParseArgs, Result] = Nothing,
    ) -> State:
        return State(
            skip=skip if skip is not Nothing else self.skip,
            left_inject=left_inject if left_inject is not Nothing else self.left_inject,
        )