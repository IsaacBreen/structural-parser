from __future__ import annotations

from typing import Optional

from structural_parser.behaviors.cast_string_as_dataclass.generators.backtrack import persist_until_both_satisfied
from structural_parser.behaviors.cast_string_as_dataclass.generators.cache import caster_cache
from structural_parser.behaviors.cast_string_as_dataclass.generators.core import structural_string_cast_generator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.funcresult import err
from structural_parser.structures.funcresult import ok
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.debug.profile.hit import hits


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


def sequential_cast(
    value: str | String,
    *tos: Combinator | Terminal,
    state: State,
    config: Config,
    session: Session,
) -> FuncResult[Result, Exception]:
    if len(tos) == 0:
        # Return an empty tuple if no types are provided
        return ok(Result(value=(), leftover=value, flow=state.flow))
    elif len(tos) == 1:
        return structural_string_cast_generator(value, tos[0], state=state, config=config, session=session).map(lambda result: result.replace(value=(result.value,)))
    else:

        hits["sequential_cast calls persist_until_both_satisfied"] += 1
        return persist_until_both_satisfied(
            value,
            *tos,
            cast1=cast1,
            cast2=cast2,
            state=state,
            config=config,
            session=session,
            state_step=state_step,
            value_step=value_step,
            combine_results=combine_results,
        )
