from __future__ import annotations

import re
from typing import Optional

from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import terminals
from structural_parser.behaviors.cast_string_as_dataclass.traits import Impl
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.debug.profile.hit import hits


@terminals.register
class RegexLiteral(Terminal, Impl):
    @staticmethod
    def __target_check__(cls: type) -> bool:
        return isinstance(cls, re.Pattern)

    @staticmethod
    def generate_casts(
        cls,
        value: str | String,
        *,
        state: State = State(),
        config: Config = Config(),
        session: Session,
    ) -> Optional[Result]:
        # Return the result if the cls matches the regex
        if isinstance(value, String):
            if value.stop is not None:
                match = cls.match(
                    value.actual_string, pos=value.start, endpos=value.stop
                )
            else:
                match = cls.match(value.actual_string, pos=value.start)
            if match:
                start, end = match.span()
                start, end = start - value.start, end - value.start
                hits["regex match"] += 1
                return Result(
                    value=str(value[start:end]),
                    leftover=value[end:],
                    leftover_choice_instructions=state.choice_instructions,
                )
        else:
            assert isinstance(value, str)
            match = cls.match(value)
            if match:
                start, end = match.span()
                hits["regex match"] += 1
                return Result(
                    value=str(value[start:end]),
                    leftover=value[end:],
                    leftover_choice_instructions=state.choice_instructions,
                )
        # Register a mismatch
        session.register_mismatch(leftover=value, expected=cls)
        hits["regex mismatch"] += 1
        return
