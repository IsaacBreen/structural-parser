from __future__ import annotations

from typing import Callable
from typing import Optional
from typing import Protocol

from structural_parser.structures.result import Result
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.controlflowmanager import ControlFlowManager



class PartialCaster(Protocol):
    def __call__(self, value, *, state: State) -> Optional[Result]:
        ...


def persist_until_both_satisfied(
    value: str | String,
    cast1: PartialCaster,
    cast2: PartialCaster,
    *,
    state: State,
    state_step: Callable[[State, Result], State],
    value_step: Callable[[str | String, Result], str | String],
    cast1_must_consume=False,
) -> Optional[tuple[Result, Result]]:
    result2 = None
    i = 0
    while result2 is None:
        result1 = cast1(value, state=state)
        if result1 is None:
            return
        if i > 0 and not result1.flow.cursor_at_end():
            raise AssertionError("Didn't get to the end of the flow while backtracking.")
        state2 = state.replace(flow=result1.flow)
        if cast1_must_consume and result1.leftover == value:
            # We must consume the input, but we didn't. Don't bother trying to cast2.
            pass
        else:
            result2 = cast2(value_step(value, result1), state=state_step(state2, result1))
            if result2 is not None:
                return result1, result2
        if state.flow == result1.flow:
            # There's nothing to backtrack to in the first cast.
            return
        state = state.replace(flow=result1.flow.forget_subsequent().increment_current().track_to(state.flow.cursor))
        i += 1