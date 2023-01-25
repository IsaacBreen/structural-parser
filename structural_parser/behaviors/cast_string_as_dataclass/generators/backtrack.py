from __future__ import annotations

from typing import Callable
from typing import Optional
from typing import Protocol

from structural_parser.structures.result import Result
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.debug.recursion_guard import recursion_guard


def can_backtrack_from(
    result: Result,
) -> bool:
    return len(result.choice_record) > 0


def make_backtrack_state(
    state: State,
    result: Result,
) -> Optional[State]:
    if not can_backtrack_from(result):
        raise ValueError("No choice instructions to backtrack with")

    state_backtrack = state.replace(choice_instructions=(result.choice_record[0] + 1, *result.choice_record[1:]))
    return state_backtrack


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
    while result2 is None:
        result1 = cast1(value, state=state)
        if result1 is None:
            return
        result2 = cast2(value_step(value, result1), state=state_step(state, result1))
        if result2 is not None:
            return result1, result2
        if not can_backtrack_from(result1):
            return
        state = make_backtrack_state(state, result1)
