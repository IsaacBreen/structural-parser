from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from typing import Generator

from structural_parser.behavior.parse.core.behavior.repeat import repeat_parse
from structural_parser.behavior.parse.core.structures.base_classes import Combinator
from structural_parser.behavior.parse.core.structures.base_classes import Terminal
from structural_parser.behavior.parse.core.structures.other.config import Config
from structural_parser.behavior.parse.core.structures.other.result import Result
from structural_parser.behavior.parse.core.structures.other.session import Session
from structural_parser.behavior.parse.core.structures.other.state import State
from structural_parser.behavior.parse.core.structures.other.statefulstring import StatefulString
from structural_parser.behavior.parse.core.structures.postponed_init import PostponedInit
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.identifier import Identifier


@dataclass(frozen=True, eq=False)
class RepeatProxy(Combinator):
    args: tuple[Combinator | Terminal, ...]
    id: Identifier

    def tree_primitivize(self) -> tuple[Combinator | Terminal, ...]:
        return self.args

    def tree_unprimitivize(self, args: tuple[Combinator | Terminal, ...]) -> RepeatProxy:
        return RepeatProxy(id=self.id, args=args)

    def init(self, args, *, config: Config) -> ~Generator[Any, Any, Any]:
        return PostponedInit(id=self.id, args=args)

    def parse_generator(
        self, value: str | StatefulString, *, state: State, config: Config, session: Session
    ) -> FuncResult[Result, Exception]:
        return repeat_parse(value, *self.args, state=state, config=config, session=session)

    def is_terminal(self, *, config: Config) -> bool:
        return False
