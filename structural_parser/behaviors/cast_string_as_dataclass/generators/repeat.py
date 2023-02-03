from __future__ import annotations

from structural_parser.behaviors.cast_string_as_dataclass.generators.backtrack import Caster
from structural_parser.behaviors.cast_string_as_dataclass.generators.backtrack import persist_until_both_satisfied
from structural_parser.behaviors.cast_string_as_dataclass.generators.core import structural_string_cast_generator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.exceptions import InvalidFlowException
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.funcresult import err
from structural_parser.structures.funcresult import ok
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


def combine_results_repeat(result1: Result, result2: Result) -> Result:
    return result2.replace(value=(result1.value, *result2.value))


def repeat_cast(
    value: str | String,
    to_repeat: Combinator | Terminal,
    *,
    state: State,
    config: Config,
    session: Session,
) -> FuncResult[Result, Exception]:
    state = state.replace(flow=state.flow.next(2))

    if state.flow.get() == 0:
        assert isinstance(structural_string_cast_generator, Caster)
        assert isinstance(repeat_cast, Caster)

        funcresult_result = persist_until_both_satisfied(
            value,
            to_repeat,
            cast1=structural_string_cast_generator,
            cast2=repeat_cast,
            state=state,
            config=config,
            session=session,
            state_step=state_step_repeat,
            value_step=value_step_repeat,
            combine_results=combine_results_repeat,
            cast1_must_consume=True,
        )
        if funcresult_result.is_ok():
            return funcresult_result

        state = state.replace(flow=state.flow.forget_subsequent().increment_current())

    if state.flow.get() == 1:
        return ok(Result(value=(), leftover=value, flow=state.flow))

    return err(InvalidFlowException(state.flow))
