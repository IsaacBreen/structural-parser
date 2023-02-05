from __future__ import annotations

from typing import Any
from typing import TYPE_CHECKING

from structural_parser.behaviors.cast_string_as_dataclass.generators.backtrack import Caster
from structural_parser.behaviors.cast_string_as_dataclass.generators.backtrack import persist_until_all_satisfied
from structural_parser.behaviors.cast_string_as_dataclass.generators.core import structural_string_cast_generator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String


def state_step(
    value: str | String,
    *tos: Combinator | Terminal,
    state: State,
    config: Config,
    session: Session,
    result: Result,
) -> State:
    state = state.replace(flow=result.flow)
    if result.leftover != value:
        # The input has advanced, so we relax the left-recursion avoidance stuff.
        state = state.replace(skip=(), left_inject=None)
    return state


def value_step(
    value: str | String,
    *tos: Combinator | Terminal,
    state: State,
    config: Config,
    session: Session,
    result: Result,
) -> str | String:
    return result.leftover


def cast1(
    value, *tos: Combinator | Terminal, state: State, config: Config, session: Session
) -> FuncResult[Result, Exception]:
    return structural_string_cast_generator(value, tos[0], state=state, config=config, session=session)


def cast2(
    value, *tos: Combinator | Terminal, state: State, config: Config, session: Session
) -> FuncResult[Result, Exception]:
    return sequential_cast(value, *tos[1:], state=state, config=config, session=session)


def combine_results(result1: Result, result2: Result) -> Result:
    return result2.replace(value=(result1.value, *result2.value))


def combine_result_values(*values: Any) -> Any:
    return values


def sequential_cast(
    value: str | String,
    *tos: Combinator | Terminal,
    state: State,
    config: Config,
    session: Session,
) -> FuncResult[Result, Exception]:
    if TYPE_CHECKING:
        assert isinstance(structural_string_cast_generator, Caster)
    return persist_until_all_satisfied(
        value,
        *tos,
        cast=structural_string_cast_generator,
        state=state,
        config=config,
        session=session,
        state_step=state_step,
        value_step=value_step,
        combine_result_values=combine_result_values,
    )
