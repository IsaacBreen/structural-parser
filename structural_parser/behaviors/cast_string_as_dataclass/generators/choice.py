from __future__ import annotations

from typing import Any
from typing import TYPE_CHECKING

from structural_parser.behaviors.cast_string_as_dataclass.generators.backtrack import StateStep
from structural_parser.behaviors.cast_string_as_dataclass.generators.backtrack import ValueStep
from structural_parser.behaviors.cast_string_as_dataclass.generators.backtrack import recurse_with_initial_value
from structural_parser.behaviors.cast_string_as_dataclass.generators.backtrack import recurse_without_initial_value
from structural_parser.behaviors.cast_string_as_dataclass.generators.core import structural_string_cast_generator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.exceptions import BacktrackException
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


def state_step(value: str | String, *choices: Combinator | Terminal, state: State, result: Result, **__) -> State:
    return state.replace(left_inject=(ParseArgs(value, choices), result), flow=result.flow)


def value_step(value: str | String, *_, **__) -> str | String:
    return value


def combine_result_values(*values: Any) -> Any:
    assert len(values) > 0
    return values[-1]


def choice_cast(
    value: str | String,
    *choices: Combinator | Terminal,
    state: State,
    config: Config,
    session: Session,
) -> FuncResult[Result, Exception]:
    if state.left_inject is not None and ParseArgs(value, choices) == state.left_inject[0]:
        return ok(state.left_inject[1].replace(flow=state.flow))
    if len(choices) == 0:
        return err(MismatchException())
    if ParseArgs(value, choices) in state.skip:
        return err(MismatchException())

    state = state.replace(skip=(*state.skip, ParseArgs(value, choices)))

    if TYPE_CHECKING:
        assert isinstance(state_step, StateStep)
        assert isinstance(value_step, ValueStep)

    return recurse_without_initial_value(
        value,
        *choices,
        cast=make_choice,
        state=state,
        config=config,
        session=session,
        state_step=state_step,
        value_step=value_step,
        combine_result_values=combine_result_values,
    )


def make_choice(
    value: str | String,
    *choices: Combinator | Terminal,
    state: State,
    config: Config,
    session: Session,
) -> FuncResult[Result, Exception]:
    state = state.replace(flow=state.flow.alloc(len(choices).bit_length()))
    while True:
        i = state.flow.get()

        if i >= len(choices):
            assert not state.flow.backtracking()
            return err(BacktrackException())

        funcresult_result = structural_string_cast_generator(
            value, choices[i], state=state, config=config, session=session
        )

        if funcresult_result.is_ok():
            return funcresult_result

        if i + 1 == len(choices):
            return funcresult_result

        state = state.replace(flow=state.flow.forget_subsequent().increment())

    raise InvalidFlowException()