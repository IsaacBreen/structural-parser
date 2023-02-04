from __future__ import annotations

from functools import partial
from typing import Callable
from typing import Protocol
from typing import runtime_checkable

from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.exceptions import BacktrackException
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.funcresult import err
from structural_parser.structures.funcresult import ok
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.debug.profile.hit import hits


@runtime_checkable
class Caster(Protocol):
    def __call__(
        self,
        value: str | String,
        *tos: Combinator | Terminal,
        state: State,
        config: Config,
        session: Session,
    ) -> FuncResult[Result, Exception]:
        ...


class StateStep(Protocol):
    def __call__(
        self,
        value: str | String,
        *tos: Combinator | Terminal,
        state: State,
        config: Config,
        session: Session,
        result: Result,
    ) -> State:
        ...


class ValueStep(Protocol):
    def __call__(
        self,
        value: str | String,
        *tos: Combinator | Terminal,
        state: State,
        config: Config,
        session: Session,
        result: Result,
    ) -> str | String:
        ...


class CombineResults(Protocol):
    def __call__(self, result1: Result, result2: Result) -> Result:
        ...


def persist_until_both_satisfied(
    value: str | String,
    *tos: Combinator | Terminal,
    cast1: Caster,
    cast2: Caster,
    state: State,
    config: Config,
    session: Session,
    state_step: StateStep,
    value_step: ValueStep,
    combine_results: CombineResults,
    cast1_must_consume: bool = False,
) -> FuncResult[Result, Exception]:
    i = 0
    while True:
        funcresult_result1 = cast1(value, *tos, state=state, config=config, session=session)
        if funcresult_result1.is_err():
            return funcresult_result1
        result1 = funcresult_result1.ok()
        if i > 0 and result1.flow.backtracking():
            raise AssertionError("Didn't get to the end of the flow while backtracking.")
        state2 = state_step(value, *tos, state=state, config=config, session=session, result=result1)
        value2 = value_step(value, *tos, state=state, config=config, session=session, result=result1)
        if cast1_must_consume and result1.leftover == value:
            # Didn't consume anything. Don't bother trying to cast2.
            pass
        else:
            funcresult_result2 = cast2(value2, *tos, state=state2, config=config, session=session)
            if funcresult_result2.is_ok():
                result2 = funcresult_result2.ok()
                return ok(combine_results(result1, result2))
        if result1.flow.cursor == state.flow.cursor:
            # We can increment, but the bits available incrementing do not belong to us - they were allocated by the callee
            # (or one of its parents).
            return err(BacktrackException())
        if not result1.flow.can_try_another_subsequent_to(state.flow.cursor):
            return err(BacktrackException())
        state = state.replace(flow=result1.flow.try_another().backtrack_to(state.flow))
        session.register_backtrack(value_start=value, value_before_fail=value2)
        hits["backtrack"] += 1
        i += 1


def recurse_non_greedy(
    value: str | String,
    *tos: Combinator | Terminal,
    cast: Caster,
    state: State,
    config: Config,
    session: Session,
    state_step: StateStep,
    value_step: ValueStep,
    combine_results: CombineResults,
    initial_result: Result | None = None,
) -> FuncResult[Result, Exception]:
    initial_state = state

    if initial_result is None:
        state = state.replace(flow=state.flow.next(2))

        funcresult_result = cast(value, *tos, state=state, config=config, session=session)

        if funcresult_result.is_err():
            while state.flow.can_try_another_subsequent_to(initial_state.flow.cursor):
                state = state.replace(flow=state.flow.try_another())
                funcresult_result = cast(value, *tos, state=state, config=config, session=session)
                if funcresult_result.is_ok():
                    break
            else:
                return funcresult_result

        result = funcresult_result.ok()

        if state.flow.get() == 0:
            return ok(result)

        assert state.flow.get() == 1

        state = state_step(value, *tos, state=state, config=config, session=session, result=result)
        value = value_step(value, *tos, state=state, config=config, session=session, result=result)

        prev_result = result
    else:
        prev_result = initial_result

    while True:
        state = state.replace(flow=state.flow.next(2))

        funcresult_result = cast(value, *tos, state=state, config=config, session=session)

        if funcresult_result.is_err():
            while state.flow.can_try_another_subsequent_to(initial_state.flow.cursor):
                state = state.replace(flow=state.flow.try_another())
                funcresult_result = cast(value, *tos, state=state, config=config, session=session)
                if funcresult_result.is_ok():
                    break
            else:
                return funcresult_result

        result = funcresult_result.ok()

        prev_result = combine_results(prev_result, result)

        if state.flow.get() == 0:
            return ok(prev_result)

        assert state.flow.get() == 1

        state = state_step(value, *tos, state=state, config=config, session=session, result=result)
        value = value_step(value, *tos, state=state, config=config, session=session, result=result)
