from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from structural_parser.structures.dataclasses import field
from structural_parser.utils.nothing import Nothing


@dataclass(frozen=True)
class State:
    call_stack: tuple[Any, ...] = ()
    recursion_resolutions: dict[Any, Any] = field(default_factory=dict)

    def replace(
        self, call_stack: tuple[Any, ...] = Nothing, recursion_resolutions: dict[Any, Any] = Nothing
    ) -> State:
        return State(
            call_stack=call_stack if call_stack is not Nothing else self.call_stack,
            recursion_resolutions=recursion_resolutions
            if recursion_resolutions is not Nothing
            else self.recursion_resolutions,
        )
