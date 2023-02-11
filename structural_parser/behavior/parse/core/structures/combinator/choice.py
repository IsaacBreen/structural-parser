from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from typing import Generator

from structural_parser.behavior.parse.core.behavior.choice import choice_parse
from structural_parser.behavior.parse.core.structures.base_classes import Combinator
from structural_parser.behavior.parse.core.structures.other.config import Config
from structural_parser.behavior.parse.core.structures.other.result import Result
from structural_parser.behavior.parse.core.structures.other.session import Session
from structural_parser.behavior.parse.core.structures.other.state import State
from structural_parser.behavior.parse.core.structures.other.statefulstring import StatefulString
from structural_parser.behavior.parse.core.structures.other.postponed_init import PostponedInit
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.identifier import Identifier
from structural_parser.utils.tree_util.registry import PrimitivizedNode


@dataclass(frozen=False)
class ChoiceProxy(Combinator):
    args: tuple[Combinator, ...]
    id: Identifier

    def tree_primitivize(self) -> PrimitivizedNode:
        return PrimitivizedNode(children=self.args)

    def init(self, args, *, config: Config) -> ~Generator[Any, Any, Any]:
        assert isinstance(args, tuple)
        return PostponedInit(id=self.id, args=args)

    def parse_generator(
        self, value: str | StatefulString, *, state: State, config: Config, session: Session
    ) -> FuncResult[Result, Exception]:
        return choice_parse(value, *self.args, state=state, config=config, session=session).map(lambda result: result.replace(value=(result.value,)))

    def is_terminal(self, *, config: Config) -> bool:
        return False
