from __future__ import annotations

from typing import Any
from typing import Generator

import cython
from cython.dataclasses import dataclass
from typing_extensions import Self

from structural_parser.behavior.parse.core.structures.base_classes import Combinator
from structural_parser.behavior.parse.core.structures.base_classes import Terminal
from structural_parser.behavior.parse.core.structures.other.config import Config
from structural_parser.behavior.parse.core.structures.other.result import Result
from structural_parser.behavior.parse.core.structures.other.session import Session
from structural_parser.behavior.parse.core.structures.other.state import State
from structural_parser.behavior.parse.core.structures.other.statefulstring import StatefulString
from structural_parser.behavior.parse.core.structures.postponed_init import PostponedInit
from structural_parser.structures.exceptions import MismatchException
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.funcresult import err
from structural_parser.structures.funcresult import ok
from structural_parser.structures.identifier import Identifier


@cython.cclass
@dataclass(frozen=True)
class LiteralProxy(Terminal):
    value_to_match: str
    id: Identifier

    def tree_primitivize(self) -> tuple[Combinator, ...]:
        return ()

    def tree_unprimitivize(self, args: tuple[Combinator, ...]) -> Self:
        return self

    def init(self, args, *, config: Config) -> ~Generator[Any, Any, Any]:
        return PostponedInit(id=self.id, args=args)

    def parse_generator(
        self, value: str | StatefulString, *, state: State, config: Config, session: Session
    ) -> FuncResult[Result, Exception]:
        # Get the literal type's value
        # Return the result if the value starts with the literal
        if value.startswith(self.value_to_match):
            return ok(
                Result(
                    value=value[: len(self.value_to_match)].minimal(),
                    leftover=value[len(self.value_to_match):],
                    flow=state.flow,
                )
            )
        else:
            # Register a mismatch
            session.register_mismatch(leftover=value, expected=self.value_to_match)
            return err(MismatchException())
