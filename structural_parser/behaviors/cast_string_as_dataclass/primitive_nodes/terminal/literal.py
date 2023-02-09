from __future__ import annotations

from structural_parser.structures.dataclasses import dataclass
from typing import Any
from typing import Generator
from typing_extensions import Self

from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.postponed_init import PostponedInit
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.exceptions import MismatchException
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.funcresult import err
from structural_parser.structures.funcresult import ok
from structural_parser.structures.identifier import Identifier
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.statefulstring import StatefulString


@dataclass(frozen=True)
class LiteralProxy(Terminal):
    value_to_match: str
    id: Identifier

    def tree_primitivize(self) -> tuple[Combinator | Terminal, ...]:
        return ()

    def tree_unprimitivize(self, args: tuple[Combinator | Terminal, ...]) -> Self:
        return self

    def init(self, args, *, config: Config) -> ~Generator[Any, Any, Any]:
        return PostponedInit(id=self.id, args=args)

    def generate_casts(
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
