from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from structural_parser.utils.nothing import Nothing


@dataclass(frozen=True)
class State:
    call_stack: tuple[Any, ...] = ()
    recursion_forgiveness_stack: tuple[Any, ...] = ()

    def replace(
        self, call_stack: tuple[Any, ...] = Nothing, recursion_forgiveness_stack: tuple[Any, ...] = Nothing
    ) -> State:
        return State(
            call_stack=call_stack if call_stack is not Nothing else self.call_stack,
            recursion_forgiveness_stack=recursion_forgiveness_stack
            if recursion_forgiveness_stack is not Nothing
            else self.recursion_forgiveness_stack,
        )
