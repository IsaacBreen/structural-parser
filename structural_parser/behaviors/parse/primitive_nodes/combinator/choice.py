from __future__ import annotations

from typing import Any
from typing import Generator

from structural_parser.behaviors.parse.generators.choice import choice_parse
from structural_parser.behaviors.parse.primitive_nodes.postponed_init import PostponedInit
from structural_parser.behaviors.parse.primitive_nodes.traits import Combinator
from structural_parser.behaviors.parse.primitive_nodes.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.dataclasses import dataclass
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.identifier import Identifier
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.statefulstring import StatefulString
from structural_parser.utils.tree_util.registry import PrimitivizedNode


@dataclass(frozen=True, eq=False)
class ChoiceProxy(Combinator):
    args: tuple[Combinator | Terminal, ...]
    id: Identifier

    def tree_primitivize(self) -> PrimitivizedNode:
        return PrimitivizedNode(children=self.args)

    def init(self, args, *, config: Config) -> ~Generator[Any, Any, Any]:
        return PostponedInit(id=self.id, args=args)

    def parse_generator(
        self, value: str | StatefulString, *, state: State, config: Config, session: Session
    ) -> FuncResult[Result, Exception]:
        return choice_parse(value, *self.args, state=state, config=config, session=session)

    def is_terminal(self, *, config: Config) -> bool:
        return False
