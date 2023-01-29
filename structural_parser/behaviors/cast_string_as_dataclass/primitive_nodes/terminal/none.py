from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String


@dataclass(frozen=True)
class NoneProxy(Terminal):
    id: Optional[int] = None

    def generate_casts(
        self, value: str | String, *, state: State, config: Config, session: Session
    ) -> Optional[Result]:
        return Result(value=None, leftover=value, flow=state.flow)
