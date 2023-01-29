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
class LiteralProxy(Terminal):
    value_to_match: str
    id: Optional[int] = None

    def generate_casts(
        self, value: str | String, *, state: State, config: Config, session: Session
    ) -> Optional[Result]:
        # Get the literal type's value
        # Return the result if the value starts with the literal
        if value.startswith(self.value_to_match):
            return Result(
                value=str(value[: len(self.value_to_match)]),
                leftover=value[len(self.value_to_match):],
                flow=state.flow,
            )
        else:
            # Register a mismatch
            session.register_mismatch(leftover=value, expected=self.value_to_match)
            return
