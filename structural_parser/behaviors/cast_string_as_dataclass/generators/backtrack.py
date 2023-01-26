from __future__ import annotations

from typing import Callable
from typing import Optional
from typing import Protocol

from structural_parser.structures.result import Result
from structural_parser.structures.state import State
from structural_parser.structures.string import String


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
) -> Optional[tuple[Result, Result]]:
    result2 = None
    i = 0
    while result2 is None:
        result1 = cast1(value, state=state)
        if result1 is None:
            return
        if i > 0:
            state = state.replace(flow=state.flow.forget_subsequent())
        else:
            state = state.replace(flow=state.flow)
        result2 = cast2(value_step(value, result1), state=state_step(state, result1))
        if result2 is not None:
            return result1, result2
        if result1.flow == state.flow:
            # We didn't advance the flow, so we're stuck in a loop.
            return
        state = state.replace(flow=result1.flow.forget_subsequent().increment_current().track_to(state.flow.cursor))
        i += 1