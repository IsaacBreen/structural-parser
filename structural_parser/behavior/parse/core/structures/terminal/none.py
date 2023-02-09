from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from typing import Generator

from typing_extensions import Self

from structural_parser.behavior.parse.core.structures.base_classes import Combinator
from structural_parser.behavior.parse.core.structures.base_classes import Terminal
from structural_parser.behavior.parse.core.structures.other.config import Config
from structural_parser.behavior.parse.core.structures.other.result import Result
from structural_parser.behavior.parse.core.structures.other.session import Session
from structural_parser.behavior.parse.core.structures.other.state import State
from structural_parser.behavior.parse.core.structures.other.statefulstring import StatefulString
from structural_parser.behavior.parse.core.structures.postponed_init import PostponedInit
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.funcresult import ok
from structural_parser.structures.identifier import Identifier


@dataclass(frozen=True)
class NoneProxy(Terminal):
    id: Identifier

    def tree_primitivize(self) -> tuple[Combinator | Terminal, ...]:
        return ()

    def tree_unprimitivize(self, args: tuple[Combinator | Terminal, ...]) -> Self:
        return self

    def init(self, args, *, config: Config) -> ~Generator[Any, Any, Any]:
        return PostponedInit(id=self.id, args=args)

    def parse_generator(
        self, value: str | StatefulString, *, state: State, config: Config, session: Session
    ) -> FuncResult[Result, Exception]:
        return ok(Result(value=None, leftover=value, flow=state.flow))
