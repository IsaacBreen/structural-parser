from __future__ import annotations

from typing import Optional

from cachetools import LRUCache

from structural_parser.behaviors.cast_string_as_dataclass.generators.backtrack import persist_until_both_satisfied
from structural_parser.behaviors.cast_string_as_dataclass.generators.cache import caster_cache
from structural_parser.behaviors.cast_string_as_dataclass.generators.core import structural_string_cast_generator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.exceptions import ChoiceException
from structural_parser.structures.exceptions import InternalError
from structural_parser.structures.exceptions import InvalidFlowException
from structural_parser.structures.exceptions import MismatchException
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.funcresult import err
from structural_parser.structures.funcresult import ok
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import ParseArgs
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.debug.profile.hit import hits


def state_step_nonrecursive(
    value: str | String,
    *choices: Combinator | Terminal,
    state: State,
    config: Config,
    session: Session,
    result: Result,
) -> State:
    return state.replace(left_inject=(ParseArgs(value, choices), result), flow=result.flow)


def state_step_recursive(
    value: str | String,
    *choices: Combinator | Terminal,
    state: State,
    config: Config,
    session: Session,
    result: Result,
) -> State:
    return state.replace(left_inject=(ParseArgs(value, choices), result), flow=result.flow)


def value_step(
    value: str | String,
    *choices: Combinator | Terminal,
    state: State,
    config: Config,
    session: Session,
    result: Result,
) -> str | String:
    return value


def combine_results(result1: Result, result2: Result) -> Result:
    return result2


# @caster_cache(LRUCache(maxsize=512))
# @caster_cache(LRUCache(maxsize=512))
# @caster_cache({})
# @caster_cache(LRUCache(maxsize=1))
def choice_cast(
    value: str | String,
    *choices: Combinator | Terminal,
    state: State,
    config: Config,
    session: Session,
) -> FuncResult[Result]:
    if state.left_inject is not None and ParseArgs(value, choices) == state.left_inject[0]:
        return ok(state.left_inject[1].replace(flow=state.flow))
    if len(choices) == 0:
        return err(MismatchException())
    if ParseArgs(value, choices) in state.skip:
        return err(MismatchException())

    hits["Append to skip"] += 1
    hits["Append to skip items total"] += len(state.skip) + 1
    state = state.replace(skip=(*state.skip, ParseArgs(value, choices)), flow=state.flow.next(2))

    if state.flow.get() == 0:
        hits["choice_cast calls persist_until_both_satisfied"] += 1
        funcresult_results = persist_until_both_satisfied(
            value,
            *choices,
            cast1=make_choice,
            cast2=choice_cast_recursive,
            state=state,
            config=config,
            session=session,
            state_step=state_step_nonrecursive,
            combine_results=combine_results,
            value_step=value_step,
        )
        if funcresult_results.is_ok():
            return funcresult_results
        state = state.replace(flow=state.flow.forget_subsequent().increment_current())

    if state.flow.get() == 1:
        return make_choice(value, *choices, state=state, config=config, session=session)

    return err(InvalidFlowException(state.flow))


def choice_cast_recursive(
    value: str | String,
    *choices: Combinator | Terminal,
    state: State,
    config: Config,
    session: Session,
) -> FuncResult[Result]:
    state = state.replace(flow=state.flow.next(2))

    if state.flow.get() == 0:
        hits["choice_cast_recursive calls persist_until_both_satisfied"] += 1
        funcresult_results = persist_until_both_satisfied(
            value,
            *choices,
            cast1=make_choice,
            cast2=choice_cast_recursive,
            state=state,
            config=config,
            session=session,
            state_step=state_step_recursive,
            value_step=value_step,
            combine_results=combine_results,
            cast1_must_consume=True,
        )
        if funcresult_results.is_ok():
            return funcresult_results
        state = state.replace(flow=state.flow.forget_subsequent().increment_current())

    if state.flow.get() == 1:
        return make_choice(value, *choices, state=state, config=config, session=session)

    return err(InvalidFlowException(state.flow))

def make_choice(
    value: str | String,
    *choices: Combinator | Terminal,
    state: State,
    config: Config,
    session: Session,
) -> FuncResult[Result]:
    state = state.replace(flow=state.flow.next(len(choices)))
    i = state.flow.get()
    while i < len(choices):
        funcresult_result = structural_string_cast_generator(value, choices[i], state=state, config=config, session=session)
        assert isinstance(funcresult_result, FuncResult)
        if funcresult_result.is_ok():
            return funcresult_result
        if not state.flow.can_increment_current():
            return err(ChoiceException())
        state = state.replace(flow=state.flow.forget_subsequent().increment_current())
        assert state.flow.get() == i + 1
        i = state.flow.get()

    return err(InvalidFlowException(state.flow))
