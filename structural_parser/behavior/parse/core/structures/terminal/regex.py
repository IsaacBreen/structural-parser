from __future__ import annotations

import re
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
class RegexProxy(Terminal):
    pattern: re.Pattern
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
        if isinstance(value, StatefulString):
            if value.stop is not None:
                match = self.pattern.match(value.value, pos=value.start, endpos=value.stop)
            else:
                match = self.pattern.match(value.value, pos=value.start)
            if match:
                start, end = match.span()
                start, end = start - value.start, end - value.start
                return ok(Result(value=value[start:end].minimal(), leftover=value[end:], flow=state.flow))
        else:
            assert isinstance(value, str)
            match = self.pattern.match(value)
            if match:
                start, end = match.span()
                return ok(Result(value=value[start:end].minimal(), leftover=value[end:], flow=state.flow))
        # Register a mismatch
        session.register_mismatch(leftover=value, expected=self.pattern)
        return err(MismatchException())
