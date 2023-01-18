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
class Skipper:
    """
    Represents arguments that should cause the parser to return without yielding.
    """
    applicable_arg_objects: tuple[ParseArgs, ...] = field(default=())

    def add(self, arg_object: ParseArgs) -> Skipper:
        return Skipper(applicable_arg_objects=self.applicable_arg_objects + (arg_object,))


@dataclass(frozen=True)
class LeftInjector:
    """
    Represents arguments that should be injected into the left side of a sequence when parsing. When it is not possible
    to inject into the left side (e.g. when a terminal is encountered rather than a designated injection point), the
    parser will return without yielding.
    """
    applicable_arg_object: ParseArgs
    result: Result


@dataclass(frozen=True)
class State:
    # mode_state: Optional[Skipper | LeftInjector] = field(default=None)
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