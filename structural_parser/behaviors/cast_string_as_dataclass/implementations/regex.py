from __future__ import annotations

import re
from typing import Any
from typing import Generator

from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import (
    terminals,
)
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.typing import U


@terminals.register
class RegexLiteral(Terminal):
    def identify(value: Any) -> bool:
        return isinstance(value, re.Pattern)

    def generate_casts(
        value: str | String,
        to: re.Pattern,
        *,
        state: State = State(),
        config: Config = Config(),
        session: Session,
    ) -> Generator[Result[U], None, None]:
        # Yield the result if the value matches the regex
        if isinstance(value, String):
            if value.stop is not None:
                match = to.match(
                    value.actual_string, pos=value.start, endpos=value.stop
                )
            else:
                match = to.match(value.actual_string, pos=value.start)
            if match:
                start, end = match.span()
                start, end = start - value.start, end - value.start
                yield Result(
                    value=str(value[start:end]),
                    leftover=value[end:],
                )
            else:
                # Register a mismatch
                session.register_mismatch(leftover=value, expected=to)
        else:
            assert isinstance(value, str)
            match = to.match(value)
            if match:
                start, end = match.span()
                yield Result(
                    value=str(value[start:end]),
                    leftover=value[end:],
                )
            else:
                # Register a mismatch
                session.register_mismatch(leftover=value, expected=to)
