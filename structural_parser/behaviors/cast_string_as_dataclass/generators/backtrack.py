from __future__ import annotations

from typing import Any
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


class CombineResultValues(Protocol):
    def __call__(self, value1: Any, value2: Any) -> Any:
        ...


def recurse_non_greedy(
    value: str | String,
    *tos: Combinator | Terminal,
    cast: Caster,
    state: State,
    config: Config,
    session: Session,
    state_step: StateStep,
    value_step: ValueStep,
    combine_result_values: CombineResultValues,
    initial_value: Any = None,
) -> FuncResult[Result, Exception]:
    initial_state = state

    if initial_value is None:
        result = None
    else:
        state = state.replace(flow=state.flow.next(2))

        result = Result(value=initial_value, leftover=value, flow=state.flow)

        if state.flow.get() == 0:
            return ok(result)
        assert state.flow.get() == 1

        state = state_step(value, *tos, state=state, config=config, session=session, result=result)
        value = value_step(value, *tos, state=state, config=config, session=session, result=result)

    while True:
        state = state.replace(flow=state.flow.next(2))

        funcresult_result = cast(value, *tos, state=state, config=config, session=session)

        if funcresult_result.is_err():
            if not state.flow.can_try_another_subsequent_to(initial_state.flow.cursor):
                return funcresult_result
            state = state.replace(flow=state.flow.try_another().backtrack())

        else:
            prev_result = result
            result = funcresult_result.ok()
            if prev_result is not None:
                result = result.replace(value=combine_result_values(prev_result.value, result.value))

            if state.flow.get() == 0:
                return ok(result)
            assert state.flow.get() == 1

            state = state_step(value, *tos, state=state, config=config, session=session, result=result)
            value = value_step(value, *tos, state=state, config=config, session=session, result=result)


def recurse_greedy(
    value: str | String,
    *tos: Combinator | Terminal,
    cast: Caster,
    state: State,
    config: Config,
    session: Session,
    state_step: StateStep,
    value_step: ValueStep,
    combine_result_values: CombineResultValues,
    initial_value: Any = None,
) -> FuncResult[Result, Exception]:
    initial_state = state

    if initial_value is None:
        funcresult_result = cast(value, *tos, state=state, config=config, session=session)
        if funcresult_result.is_err():
            return funcresult_result
        result = funcresult_result.ok()

        state = state_step(value, *tos, state=state, config=config, session=session, result=result)
        value = value_step(value, *tos, state=state, config=config, session=session, result=result)
    else:
        result = Result(value=initial_value, leftover=value, flow=state.flow)

    state = state_step(value, *tos, state=state, config=config, session=session, result=result)
    value = value_step(value, *tos, state=state, config=config, session=session, result=result)
    prev_result = result

    state = state.replace(flow=state.flow.next(2))
    if state.flow.get() == 1:
        return ok(result)
    assert state.flow.get() == 0

    while True:
        funcresult_result = cast(value, *tos, state=state, config=config, session=session)

        if funcresult_result.is_err():
            if not state.flow.can_try_another_subsequent_to(initial_state.flow.cursor):
                return ok(prev_result)
            state = state.replace(flow=state.flow.try_another())

        else:
            result = funcresult_result.ok()
            result = result.replace(value=combine_result_values(prev_result.value, result.value))

            state = state_step(value, *tos, state=state, config=config, session=session, result=result)
            value = value_step(value, *tos, state=state, config=config, session=session, result=result)
            prev_result = result

            state = state.replace(flow=state.flow.next(2))
            if state.flow.get() == 1:
                return ok(result)
            assert state.flow.get() == 0


def recurse(
    value: str | String,
    *tos: Combinator | Terminal,
    cast: Caster,
    state: State,
    config: Config,
    session: Session,
    state_step: StateStep,
    value_step: ValueStep,
    combine_result_values: CombineResultValues,
    initial_value: Any = None,
    greedy: bool = False,
) -> FuncResult[Result, Exception]:
    f = recurse_greedy if greedy else recurse_non_greedy
    return f(
        value,
        *tos,
        cast=cast,
        state=state,
        config=config,
        session=session,
        state_step=state_step,
        value_step=value_step,
        combine_result_values=combine_result_values,
        initial_value=initial_value,
    )


def persist_until_all_satisfied(
    value: str | String,
    *tos: Combinator | Terminal,
    cast: Caster,
    state: State,
    config: Config,
    session: Session,
    state_step: StateStep,
    value_step: ValueStep,
    combine_result_values: CombineResultValues,
) -> FuncResult[Result, Exception]:
    value_stack = [value]
    tos_stack = list(reversed(tos))
    tos_done_stack = []
    state_stack = [state]
    result_value_stack = []

    while True:
        value = value_stack.pop()
        state = state_stack.pop()
        to = tos_stack.pop()

        funcresult_result = cast(value, to, state=state, config=config, session=session)

        if funcresult_result.is_err():
            while state_stack:
                value = value_stack.pop()
                state_prev = state_stack.pop()
                result_value_stack.pop()
                if state.flow.can_try_another_subsequent_to(state_prev.flow.cursor):
                    state_prev_backtracked = state_prev.replace(
                        flow=state.flow.try_another().backtrack_to(state_prev.flow)
                    )
                    value_stack.append(value)
                    state_stack.append(state_prev_backtracked)
                    break
            else:
                return funcresult_result

            tos_stack.append(to)
            tos_stack.append(tos_done_stack.pop())

        else:
            result = funcresult_result.ok()

            value_stack.append(value)
            value_stack.append(value_step(value, to, state=state, config=config, session=session, result=result))

            tos_done_stack.append(to)

            state_stack.append(state)
            state_stack.append(state_step(value, to, state=state, config=config, session=session, result=result))

            result_value_stack.append(result.value)

            if not tos_stack:
                break
    return ok(result.replace(value=combine_result_values(*result_value_stack)))
