from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from typing import Generator
from typing import Optional

from structural_parser.behaviors.cast_string_as_dataclass.generators.choice import choice_cast
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.postponed_init import PostponedInit
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.identifier import Identifier
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.funcresult import err
from structural_parser.structures.funcresult import ok
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.tree_util.registry import PrimitivizedNode


@dataclass(frozen=True, eq=False)
class ChoiceProxy(Combinator):
    args: tuple[Combinator | Terminal, ...]
    id: Identifier

    def tree_primitivize(self) -> PrimitivizedNode:
        return PrimitivizedNode(children=self.args)

    def init(self, args, *, config: Config) -> ~Generator[Any, Any, Any]:
        return PostponedInit(id=self.id, args=args)

    def generate_casts(
        self, value: str | String, *, state: State, config: Config, session: Session
    ) -> FuncResult[Result, Exception]:
        return choice_cast(value, *self.args, state=state, config=config, session=session)
