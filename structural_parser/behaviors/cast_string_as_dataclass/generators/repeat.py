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
) -> Optional[Result]:
    # return structural_string_cast_generator(value, tuple[to_repeat, NoneType | to_repeat], state=state, config=config, session=session)
    result_first = structural_string_cast_generator(value, to_repeat, state=state, config=config, session=session)

    if result_first is None:
        return Result(value=(), leftover=value, flow=state.flow)
    if result_first.leftover == value:
        # The leftover string is the same as the input string, so there's no point in repeating.
        return Result(value=(), leftover=value, flow=result_first.flow)

    state = state.replace(flow=result_first.flow.next())

    if state.flow.get() == 0:
        # The input has advanced, so we can get rid of the left-recursion stuff.
        state = state.replace(skip=(), left_inject=immutabledict())

        result_rest = repeat_cast(result_first.leftover, to_repeat, state=state, config=config, session=session)

        if result_rest is not None:
            return result_rest.replace(value=(result_first.value, *result_rest.value))

        state = state.replace(flow=state.flow.forget_subsequent().increment_current())
    assert state.flow.get() == 1
    return result_first.replace(value=(result_first.value,))
