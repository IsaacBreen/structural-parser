from __future__ import annotations

from typing import Any
from typing import Protocol
from typing import runtime_checkable

from structural_parser.behavior.parse.core.structures.base_classes import Combinator
from structural_parser.behavior.parse.core.structures.base_classes import Terminal
from structural_parser.behavior.parse.core.structures.other.config import Config
from structural_parser.behavior.parse.core.structures.other.result import Result
from structural_parser.behavior.parse.core.structures.other.session import Session
from structural_parser.behavior.parse.core.structures.other.state import State
from structural_parser.behavior.parse.core.structures.other.statefulstring import StatefulString
from structural_parser.structures.exceptions import InvalidFlowException
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.funcresult import err
from structural_parser.structures.funcresult import ok


@runtime_checkable
class Parser(Protocol):
    def __call__(
        self,
        value: str | StatefulString,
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
        value: str | StatefulString,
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
        value: str | StatefulString,
        *tos: Combinator | Terminal,
        state: State,
        config: Config,
        session: Session,
        result: Result,
    ) -> str | StatefulString:
        ...


class CombineResultValues(Protocol):
    def __call__(self, value1: Any, value2: Any) -> Any:
        ...


def persist_until_all_satisfied(
    value: str | StatefulString,
    *tos: Combinator | Terminal,
    parsefn: Parser,
    state: State,
    config: Config,
    session: Session,
    state_step: StateStep,
    value_step: ValueStep,
    combine_result_values: CombineResultValues,
) -> FuncResult[Result, Exception]:
    result = Result(value=(), leftover=value, flow=state.flow)
    continuation_stack = []
    result_values = []
    i = 0
    while i < len(tos):
        funcresult_result = parsefn(value, tos[i], state=state, config=config, session=session)

        if funcresult_result.is_err():
            if not continuation_stack:
                return funcresult_result
            i, value, state_prev, flow_cursor_before, flow_cursor_after = continuation_stack.pop()
            state = state_prev.replace(
                flow=state.flow.forget_subsequent(flow_cursor_after)
                .increment(flow_cursor_after)
                .backtrack_to_cursor(flow_cursor_before)
            )
            result_values.pop()
        else:
            result = funcresult_result.ok()

            if state.flow.cursor != result.flow.cursor:
                continuation_stack.append((i, value, state, state.flow.cursor, result.flow.cursor))

            result_values.append(result.value)

            value_new = value_step(value, *tos, state=state, config=config, session=session, result=result)
            state_new = state_step(value, *tos, state=state, config=config, session=session, result=result)
            value, state = value_new, state_new
            i += 1

    return ok(result.replace(value=combine_result_values(*result_values)))


def recurse_with_initial_value(
    value: str | StatefulString,
    *tos: Combinator | Terminal,
    parsefn: Parser,
    state: State,
    config: Config,
    session: Session,
    state_step: StateStep,
    value_step: ValueStep,
    combine_result_values: CombineResultValues,
    greedy: bool = False,
) -> FuncResult[Result, Exception]:
    state = state.replace(flow=state.flow.alloc(1))
    if state.flow.get() == (not greedy):
        funcresult_result = recurse_without_initial_value(
            value,
            *tos,
            parsefn=parsefn,
            state=state,
            config=config,
            session=session,
            state_step=state_step,
            value_step=value_step,
            combine_result_values=combine_result_values,
            greedy=greedy,
        )
        if not greedy or funcresult_result.is_ok():
            return funcresult_result
        else:
            state = state.replace(flow=state.flow.forget_subsequent().increment())

    if state.flow.get() == greedy:
        return ok(Result(value=combine_result_values(), leftover=value, flow=state.flow))

    return err(InvalidFlowException())


def recurse_without_initial_value(
    value: str | StatefulString,
    *tos: Combinator | Terminal,
    parsefn: Parser,
    state: State,
    config: Config,
    session: Session,
    state_step: StateStep,
    value_step: ValueStep,
    combine_result_values: CombineResultValues,
    greedy: bool = False,
) -> FuncResult[Result, Exception]:
    continuation_stack = []
    result_values = []

    while True:
        state = state.replace(flow=state.flow.alloc(1))

        if state.flow.get() <= 1:
            funcresult_result = parsefn(value, *tos, state=state, config=config, session=session)

            if funcresult_result.is_ok():
                result = funcresult_result.ok()
                if greedy and value == result.leftover:
                    state = state.replace(flow=state.flow.forget_subsequent().increment().backtrack())
                    result = result.replace(flow=result.flow.increment(state.flow.cursor))

                if state.flow.get() == greedy:
                    result_values.append(result.value)
                    return ok(result.replace(value=combine_result_values(*result_values)))

                elif state.flow.get() == (not greedy):
                    continuation_stack.append((value, state, state.flow.cursor, result.flow.cursor))

                    result_values.append(result.value)

                    value = value_step(value, *tos, state=state, config=config, session=session, result=result)
                    state = state_step(value, *tos, state=state, config=config, session=session, result=result)
                    continue

        if state.flow.has_prescribed_future():
            state = state.replace(flow=state.flow.forget_subsequent().increment().backtrack())
        elif continuation_stack:
            value, state_prev, flow_cursor_before, flow_cursor_after = continuation_stack.pop()
            state = state_prev.replace(
                flow=state.flow.backtrack_to_cursor(flow_cursor_before).backtrack().forget_subsequent(flow_cursor_after)
            )
            if greedy and state.flow.get(flow_cursor_before) == 0:
                state = state.replace(flow=state.flow.increment(flow_cursor_before))
            else:
                state = state.replace(flow=state.flow.increment(flow_cursor_after))
            result_values.pop()
        else:
            return err(InvalidFlowException())
