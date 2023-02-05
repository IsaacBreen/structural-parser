from __future__ import annotations

from typing import Any
from typing import TYPE_CHECKING

from structural_parser.behaviors.cast_string_as_dataclass.generators.backtrack import Caster
from structural_parser.behaviors.cast_string_as_dataclass.generators.backtrack import recurse
from structural_parser.behaviors.cast_string_as_dataclass.generators.core import structural_string_cast_generator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String


def state_step_repeat(
    value: str | String,
    *choices: Combinator | Terminal,
    state: State,
    config: Config,
    session: Session,
    result: Result,
) -> State:
    return state.replace(flow=result.flow)


def value_step_repeat(
    value: str | String,
    *choices: Combinator | Terminal,
    state: State,
    config: Config,
    session: Session,
    result: Result,
) -> str | String:
    return result.leftover


def combine_result_values_repeat(value1: Any, value2: Any) -> Any:
    return (*value1, value2)


def repeat_cast(
    value: str | String,
    to_repeat: Combinator | Terminal,
    *,
    state: State,
    config: Config,
    session: Session,
) -> FuncResult[Result, Exception]:
    if TYPE_CHECKING:
        assert isinstance(structural_string_cast_generator, Caster)
    return recurse(
        value,
        to_repeat,
        state=state,
        config=config,
        session=session,
        state_step=state_step_repeat,
        value_step=value_step_repeat,
        combine_result_values=combine_result_values_repeat,
        initial_value=(),
        cast=structural_string_cast_generator,
        greedy=True,
    )
