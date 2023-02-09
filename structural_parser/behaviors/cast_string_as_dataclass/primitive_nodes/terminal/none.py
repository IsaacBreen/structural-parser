from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.funcresult import err
from structural_parser.structures.funcresult import ok
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.statefulstring import StatefulString

from structural_parser.structures.identifier import Identifier

@dataclass(frozen=True)
class NoneProxy(Terminal):
    id: Identifier

    def generate_casts(
        self, value: str | StatefulString, *, state: State, config: Config, session: Session
    ) -> FuncResult[Result, Exception]:
        return ok(Result(value=None, leftover=value, flow=state.flow))
