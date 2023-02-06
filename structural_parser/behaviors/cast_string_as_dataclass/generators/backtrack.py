from __future__ import annotations

from typing import Any
from typing import Protocol
from typing import TYPE_CHECKING
from typing import runtime_checkable

from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.funcresult import FuncResult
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


@runtime_checkable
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


@runtime_checkable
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
    result = Result(value=combine_result_values(()), leftover=value, flow=state.flow)
    value_state_result_value_stack = []
    i = 0
    while i < len(tos):
        to = tos[i]

        funcresult_result = cast(value, to, state=state, config=config, session=session)

        if funcresult_result.is_err():
            while i > 0:
                i -= 1
                value, state_prev, result_value = value_state_result_value_stack.pop()
                if state.flow.can_try_another_subsequent_to(state_prev.flow.cursor):
                    state = state_prev.replace(flow=state.flow.try_another().backtrack_to(state_prev.flow))
                    break
            else:
                return funcresult_result

        else:
            result = funcresult_result.ok()

            value_state_result_value_stack.append((value, state, result.value))

            value_new = value_step(value, to, state=state, config=config, session=session, result=result)
            state_new = state_step(value, to, state=state, config=config, session=session, result=result)
            value, state = value_new, state_new
            i += 1

    result_values = [item[2] for item in value_state_result_value_stack]
    return ok(result.replace(value=combine_result_values(*result_values)))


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
    initial_state = state

    state = state.replace(flow=state.flow.alloc(1))

    if greedy and initial_value is not None:
        prev_result = Result(value=initial_value, leftover=value, flow=state.flow)
    else:
        prev_result = None

    if greedy or initial_value is None:
        funcresult_result = cast(value, *tos, state=state, config=config, session=session)
    else:
        funcresult_result = ok(Result(value=initial_value, leftover=value, flow=state.flow))

    while True:
        if funcresult_result.is_err():
            if not state.flow.can_try_another_subsequent_to(initial_state.flow.cursor):
                if not greedy or prev_result is None:
                    return funcresult_result
                else:
                    if TYPE_CHECKING:
                        assert isinstance(prev_result, Result)
                    return ok(prev_result)
            state = state.replace(flow=state.flow.try_another())

        else:
            result = funcresult_result.ok()
            if prev_result is not None:
                result = result.replace(value=combine_result_values(prev_result.value, result.value))

            if state.flow.get() == greedy:
                return ok(result)
            assert state.flow.get() != greedy

            state = state_step(value, *tos, state=state, config=config, session=session, result=result)
            value = value_step(value, *tos, state=state, config=config, session=session, result=result)

            state = state.replace(flow=state.flow.alloc(1))
            prev_result = result

        funcresult_result = cast(value, *tos, state=state, config=config, session=session)
