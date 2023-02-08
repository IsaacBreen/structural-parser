from __future__ import annotations

from typing import Any
from typing import Protocol
from typing import runtime_checkable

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
    result = Result(value=(), leftover=value, flow=state.flow)
    continuation_stack = []
    result_values = ()
    i = 0
    while i < len(tos):
        to = tos[i]

        funcresult_result = cast(value, to, state=state, config=config, session=session)

        if funcresult_result.is_err():
            if continuation_stack:
                i, value, state, result_values = continuation_stack.pop()
                continue
            else:
                return funcresult_result

        else:
            result = funcresult_result.ok()

            if state.flow.cursor != result.flow.cursor:
                state_continuation = state.replace(flow=result.flow.increment().backtrack_to(state.flow))
                continuation_stack.append((i, value, state_continuation, result_values))

            result_values += (result.value,)

            value_new = value_step(value, to, state=state, config=config, session=session, result=result)
            state_new = state_step(value, to, state=state, config=config, session=session, result=result)
            value, state = value_new, state_new
            i += 1

    return ok(result.replace(value=combine_result_values(*result_values)))


def recurse_with_initial_value(
    value: str | String,
    *tos: Combinator | Terminal,
    cast: Caster,
    state: State,
    config: Config,
    session: Session,
    state_step: StateStep,
    value_step: ValueStep,
    combine_result_values: CombineResultValues,
    greedy: bool = False,
) -> FuncResult[Result, Exception]:
    state = state.replace(flow=state.flow.alloc(1))
    if not greedy:
        if state.flow.get() == 0:
            return ok(Result(value=combine_result_values(), leftover=value, flow=state.flow))

        if state.flow.get() == 1:
            funcresult_result = recurse_without_initial_value(
                value,
                *tos,
                cast=cast,
                state=state,
                config=config,
                session=session,
                state_step=state_step,
                value_step=value_step,
                combine_result_values=combine_result_values,
                greedy=greedy,
            )
            if funcresult_result.is_ok():
                result = funcresult_result.ok()
                return ok(result.replace(value=combine_result_values(result.value)))
            else:
                return funcresult_result

        return err(InvalidFlowException())

    else:
        if state.flow.get() == 0:
            funcresult_result = recurse_without_initial_value(
                value,
                *tos,
                cast=cast,
                state=state,
                config=config,
                session=session,
                state_step=state_step,
                value_step=value_step,
                combine_result_values=combine_result_values,
                greedy=greedy,
            )
            if funcresult_result.is_ok():
                return funcresult_result
            else:
                state = state.replace(flow=state.flow.increment())

        if state.flow.get() == 1:
            return ok(Result(value=combine_result_values(), leftover=value, flow=state.flow))

        return err(InvalidFlowException())


def recurse_without_initial_value(
    value: str | String,
    *tos: Combinator | Terminal,
    cast: Caster,
    state: State,
    config: Config,
    session: Session,
    state_step: StateStep,
    value_step: ValueStep,
    combine_result_values: CombineResultValues,
    greedy: bool = False,
) -> FuncResult[Result, Exception]:
    if not greedy:
        continuation_stack = []
        result_values = ()

        while True:
            state = state.replace(flow=state.flow.alloc(1))

            funcresult_result = cast(value, *tos, state=state, config=config, session=session)

            if state.flow.get() == 0:
                if funcresult_result.is_ok():
                    result = funcresult_result.ok()
                    result_values = list(result_values) + [result.value]
                    return ok(result.replace(value=combine_result_values(*result_values)))
                else:
                    if state.flow.has_prescribed_future():
                        state = state.replace(flow=state.flow.increment().backtrack())
                        continue
                    elif continuation_stack:
                        value, state, result_values = continuation_stack.pop()
                        continue
                    else:
                        return funcresult_result

            elif state.flow.get() == 1:
                if funcresult_result.is_ok():
                    result = funcresult_result.ok()

                    if state.flow.cursor != result.flow.cursor:
                        state_continuation = state.replace(flow=result.flow.increment().backtrack_to(state.flow).backtrack(1))
                        continuation_stack.append((value, state_continuation, result_values))

                    result_values += (result.value,)

                    value = value_step(value, *tos, state=state, config=config, session=session, result=result)
                    state = state_step(value, *tos, state=state, config=config, session=session, result=result)

                else:
                    if state.flow.has_prescribed_future():
                        state = state.replace(flow=state.flow.increment().backtrack())
                        continue
                    elif continuation_stack:
                        value, state, result_values = continuation_stack.pop()
                        continue
                    else:
                        return funcresult_result

            else:
                if state.flow.has_prescribed_future():
                    state = state.replace(flow=state.flow.increment().backtrack())
                    continue
                elif continuation_stack:
                    value, state, result_values = continuation_stack.pop()
                    continue
                else:
                    return err(InvalidFlowException())

    else:
        continuation_stack = []
        result_values = ()

        while True:
            state = state.replace(flow=state.flow.alloc(1))

            funcresult_result = cast(value, *tos, state=state, config=config, session=session)

            if state.flow.get() == 0:
                if funcresult_result.is_ok():
                    result = funcresult_result.ok()

                    state_continuation = state.replace(flow=result.flow.increment().backtrack_to(state.flow).backtrack(1))
                    continuation_stack.append((value, state_continuation, result_values))

                    result_values += (result.value,)

                    value = value_step(value, *tos, state=state, config=config, session=session, result=result)
                    state = state_step(value, *tos, state=state, config=config, session=session, result=result)

                else:
                    if state.flow.has_prescribed_future():
                        state = state.replace(flow=state.flow.increment().backtrack())
                        continue
                    elif continuation_stack:
                        value, state, result_values = continuation_stack.pop()
                        continue
                    else:
                        return funcresult_result

            elif state.flow.get() == 1:
                if funcresult_result.is_ok():
                    result = funcresult_result.ok()
                    result_values = list(result_values) + [result.value]
                    return ok(result.replace(value=combine_result_values(*result_values)))
                else:
                    if state.flow.has_prescribed_future():
                        state = state.replace(flow=state.flow.increment().backtrack())
                        continue
                    elif continuation_stack:
                        value, state, result_values = continuation_stack.pop()
                        continue
                    else:
                        return funcresult_result


            else:
                if state.flow.has_prescribed_future():
                    state = state.replace(flow=state.flow.increment().backtrack())
                    continue
                elif continuation_stack:
                    value, state, result_values = continuation_stack.pop()
                    continue
                else:
                    return err(InvalidFlowException())
