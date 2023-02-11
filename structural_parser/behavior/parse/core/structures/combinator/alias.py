from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from typing import Generator

from structural_parser.behavior.parse.core.behavior.core import parse_generator
from structural_parser.behavior.parse.core.structures.base_classes import Combinator
from structural_parser.behavior.parse.core.structures.other.config import Config
from structural_parser.behavior.parse.core.structures.other.result import Result
from structural_parser.behavior.parse.core.structures.other.session import Session
from structural_parser.behavior.parse.core.structures.other.state import State
from structural_parser.behavior.parse.core.structures.other.statefulstring import StatefulString
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.identifier import Identifier
from structural_parser.utils.tree_util.registry import PrimitivizedNode


@dataclass(frozen=False)
class Alias(Combinator):
    id: Identifier

    def tree_primitivize(self) -> PrimitivizedNode:
        raise NotImplementedError

    def init(self, args, *, config: Config) -> ~Generator[Any, Any, Any]:
        assert isinstance(args, tuple)
        return config.symbol_table[self.id].init(args, config=config)

    def parse_generator(
        self, value: str | StatefulString, *, state: State, config: Config, session: Session
    ) -> FuncResult[Result, Exception]:
        return config.symbol_table[self.id].parse_generator(value, state=state, config=config, session=session)

    def is_terminal(self, *, config: Config) -> bool:
        return config.symbol_table[self.id].is_terminal(config=config)
