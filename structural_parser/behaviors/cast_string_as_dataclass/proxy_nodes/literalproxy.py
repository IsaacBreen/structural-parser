from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String


@dataclass(frozen=False)
class LiteralProxy(Terminal):
    id: int
    value_to_match: str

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


@dataclass(frozen=False)
class RegexProxy(Terminal):
    id: int
    pattern: str

    def generate_casts(
        self, value: str | String, *, state: State, config: Config, session: Session
    ) -> Optional[Result]:
        if isinstance(value, String):
            if value.stop is not None:
                match = re.compile(self.pattern).match(
                    value.actual_string, pos=value.start, endpos=value.stop
                )
            else:
                match = re.compile(self.pattern).match(value.actual_string, pos=value.start)
            if match:
                start, end = match.span()
                start, end = start - value.start, end - value.start
                return Result(
                    value=str(value[start:end]),
                    leftover=value[end:],
                    flow=state.flow,
                )
        else:
            assert isinstance(value, str)
            match = re.compile(self.pattern).match(value)
            if match:
                start, end = match.span()
                return Result(
                    value=str(value[start:end]),
                    leftover=value[end:],
                    flow=state.flow,
                )
        # Register a mismatch
        session.register_mismatch(leftover=value, expected=self.pattern)
        return
