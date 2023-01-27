from __future__ import annotations

from types import NoneType
from typing import Optional
from typing import Type

from immutabledict import immutabledict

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
    min_reps: int = 0,
) -> Optional[Result]:

    state = state.replace(flow=state.flow.next())

    if state.flow.get() == 0:
        result_first = structural_string_cast_generator(value, to_repeat, state=state, config=config, session=session)

        # If the first cast succeeded *and* the input advanced, then we can try to cast the rest. If the input didn't
        # advance then we can't cast the rest because we'd be stuck in an infinite loop.
        if result_first is not None and result_first.leftover != value:
            # The input has advanced, so we can get rid of the left-recursion stuff.
            state_rest = state.replace(skip=(), left_inject=immutabledict(), flow=result_first.flow)

            result_rest = repeat_cast(
                result_first.leftover, to_repeat, state=state_rest, config=config, session=session, min_reps=1
            )

            if result_rest is not None:
                return result_rest.replace(value=(result_first.value, *result_rest.value))

        state = state.replace(flow=state.flow.forget_subsequent().increment_current())

    if state.flow.get() == 1:
        result = structural_string_cast_generator(value, to_repeat, state=state, config=config, session=session)
        if result is not None:
            return result.replace(value=(result.value,))

        state = state.replace(flow=state.flow.forget_subsequent().increment_current())

    if state.flow.get() == 2:
        if min_reps == 0:
            return Result(value=(), leftover=value, flow=state.flow)

        # Either the result mismatch, or it matched but the leftover string is the same as the input string,
        # so there's no point in repeating.
