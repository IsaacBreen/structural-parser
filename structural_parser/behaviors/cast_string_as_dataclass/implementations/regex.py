from __future__ import annotations

import re
from typing import Generator

from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import terminals
from structural_parser.behaviors.cast_string_as_dataclass.traits import Impl
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String


@terminals.register
class RegexLiteral(Terminal, Impl):
    @staticmethod
    def __target_check__(cls: type) -> bool:
        return isinstance(cls, re.Pattern)

    def generate_casts(
        self: str | String,
        to: re.Pattern,
        *,
        state: State = State(),
        config: Config = Config(),
        session: Session,
    ) -> Generator[Result, None, None]:
        # Yield the result if the value matches the regex
        if isinstance(self, String):
            if self.stop is not None:
                match = to.match(
                    self.actual_string, pos=self.start, endpos=self.stop
                )
            else:
                match = to.match(self.actual_string, pos=self.start)
            if match:
                start, end = match.span()
                start, end = start - self.start, end - self.start
                yield Result(
                    value=str(self[start:end]),
                    leftover=self[end:],
                )
            else:
                # Register a mismatch
                session.register_mismatch(leftover=self, expected=to)
        else:
            assert isinstance(self, str)
            match = to.match(self)
            if match:
                start, end = match.span()
                yield Result(
                    value=str(self[start:end]),
                    leftover=self[end:],
                )
            else:
                # Register a mismatch
                session.register_mismatch(leftover=self, expected=to)
