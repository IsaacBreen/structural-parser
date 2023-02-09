from __future__ import annotations

from structural_parser.structures.dataclasses import dataclass
from typing import Any
from typing import Generator
from typing_extensions import Self

from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.postponed_init import PostponedInit
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.funcresult import ok
from structural_parser.structures.identifier import Identifier
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.statefulstring import StatefulString


@dataclass(frozen=True)
class NoneProxy(Terminal):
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
        return ok(Result(value=None, leftover=value, flow=state.flow))
