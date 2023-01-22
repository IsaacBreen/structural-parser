from __future__ import annotations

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
from structural_parser.utils.debug.profile.hit import hits


def repeat_cast(
    value: str | String,
    to_repeat: Type[Combinator | Terminal | RegisteredNode],
    *,
    state: State = State(),
    config: Config = Config(),
    session: Session,
) -> Result:
    result_first = structural_string_cast_generator(value, to_repeat, state=state, config=config, session=session)

    # If the leftover string is the same as the input string, there's no point in repeating.
    if result_first is None or result_first.leftover == value:
        return Result(value=(), leftover=value)

    # The input has advanced, so we can get rid of the left-recursion stuff.
    state_rest = state.replace(skip=(), left_inject=immutabledict())
    hits["repeat_cast calls repeat_cast"] += 1
    result_rest = repeat_cast(
        result_first.leftover,
        to_repeat,
        state=state_rest,
        config=config,
        session=session,
    )
    if result_rest is None:
        return Result(value=(), leftover=value)
    else:
        return Result(
            value=(result_first.value, *result_rest.value),
            leftover=result_rest.leftover,
        )
