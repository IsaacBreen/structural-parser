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
class RecursionHandler:
    class Mode(Enum):
        RAISE = "raise"
        INJECT = "substitute"
        IGNORE = "ignore"

    mode: Mode = field(default=Mode.RAISE)
    applicable_to: tuple[ParseArgs] = field(default=())
    results: dict[ParseArgs, Result] = field(default_factory=dict)

    def replace(self, mode: Mode = Nothing, applicable_to: tuple[ParseArgs] = Nothing, results: dict[ParseArgs, Result] = Nothing) -> RecursionHandler:
        kwargs = {}
        if mode is not Nothing:
            kwargs["mode"] = mode
        if applicable_to is not Nothing:
            kwargs["applicable_to"] = applicable_to
        if results is not Nothing:
            kwargs["results"] = results
        return RecursionHandler(**kwargs)


@dataclass(frozen=True)
class State:
    call_stack: tuple[Any, ...] = ()
    recursion_resolutions: dict[Any, Any] = field(default_factory=dict)
    recursion_handler: RecursionHandler = field(default=RecursionHandler())

    def replace(
        self, call_stack: tuple[Any, ...] = Nothing, recursion_resolutions: dict[Any, Any] = Nothing, recursion_handler: RecursionHandler = Nothing
    ) -> State:
        kwargs = {}
        if call_stack is not Nothing:
            kwargs["call_stack"] = call_stack
        if recursion_resolutions is not Nothing:
            kwargs["recursion_resolutions"] = recursion_resolutions
        if recursion_handler is not Nothing:
            kwargs["recursion_handler"] = recursion_handler
        return State(**kwargs)