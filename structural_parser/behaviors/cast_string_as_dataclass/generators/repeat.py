from __future__ import annotations

from typing import Optional
from typing import Type

from immutabledict import immutabledict

from structural_parser.behaviors.cast_string_as_dataclass.generators.backtrack import persist_until_both_satisfied
from structural_parser.behaviors.cast_string_as_dataclass.generators.core import structural_string_cast_generator
from structural_parser.behaviors.cast_string_as_dataclass.special_types import RegisteredNode
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String


def repeat_cast(
    value: str | String,
    to_repeat: Type[Combinator | Terminal | RegisteredNode],
    *,
    state: State,
    config: Config,
    session: Session,
) -> Optional[Result]:
    def state_step(state: State, result: Result) -> State:
        return state

    def value_step(value: str | String, result: Result) -> str | String:
        return result.leftover

    def cast1(value: str | String, *, state: State) -> Optional[Result]:
        return structural_string_cast_generator(value, to_repeat, state=state, config=config, session=session)

    def cast2(value: str | String, *, state: State) -> Optional[Result]:
        result = repeat_cast(value, to_repeat, state=state, config=config, session=session)
        if result is None or len(result.leftover) == len(value):
            return
        return result


    state = state.replace(flow=state.flow.next())

    if state.flow.get() == 0:
        results = persist_until_both_satisfied(
            value, cast1, cast2, state=state, state_step=state_step, value_step=value_step
        )
        if results is not None:
            result_nonrecursive, result_recursive = results
            return result_recursive
        state = state.replace(flow=state.flow.forget_subsequent().increment_current())

    assert state.flow.get() == 1
    return cast1(value, state=state)
