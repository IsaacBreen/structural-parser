from __future__ import annotations

from typing import Any
from typing import TYPE_CHECKING

from structural_parser.behavior.parse.core.behavior.backtrack import StateStep
from structural_parser.behavior.parse.core.behavior.backtrack import ValueStep
from structural_parser.behavior.parse.core.behavior.backtrack import recurse_without_initial_value
from structural_parser.behavior.parse.core.behavior.core import parse_generator
from structural_parser.behavior.parse.core.structures.base_classes import Combinator
from structural_parser.behavior.parse.core.structures.other.config import Config
from structural_parser.behavior.parse.core.structures.other.result import Result
from structural_parser.behavior.parse.core.structures.other.session import Session
from structural_parser.behavior.parse.core.structures.other.state import ParseArgs
from structural_parser.behavior.parse.core.structures.other.state import State
from structural_parser.behavior.parse.core.structures.other.statefulstring import StatefulString
from structural_parser.structures.exceptions import BacktrackException
from structural_parser.structures.exceptions import MismatchException
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.funcresult import err
from structural_parser.structures.funcresult import ok
from structural_parser.utils.debug.profile.hit import hits


def state_step(
    value: str | StatefulString,
    *choices: Combinator,
    state: State,
    result: Result,
    **__
) -> State:
    return state.replace(left_inject=(ParseArgs(value, choices), result), flow=result.flow)


def value_step(value: str | StatefulString, *_, **__) -> str | StatefulString:
    return value


def combine_result_values(*values: Any) -> Any:
    assert len(values) > 0
    return values[-1]


def choice_parse(
    value: str | StatefulString,
    *choices: Combinator,
    state: State,
    config: Config,
    session: Session,
) -> FuncResult[Result, Exception]:
    if state.left_inject is not None and ParseArgs(value, choices) == state.left_inject[0]:
        hits["Left Inject"] += 1
        return ok(state.left_inject[1].replace(flow=state.flow))
    if ParseArgs(value, choices) in state.skip:
        hits["Skip"] += 1
        return err(MismatchException())

    state = state.replace(skip=(*state.skip, ParseArgs(value, choices)))

    if TYPE_CHECKING:
        assert isinstance(state_step, StateStep)
        assert isinstance(value_step, ValueStep)

    return recurse_without_initial_value(
        value,
        *choices,
        parsefn=make_choice,
        state=state,
        config=config,
        session=session,
        state_step=state_step,
        value_step=value_step,
        combine_result_values=combine_result_values,
        greedy=False,
    )


def make_choice(
    value: str | StatefulString,
    *choices: Combinator,
    state: State,
    config: Config,
    session: Session,
) -> FuncResult[Result, Exception]:
    state = state.replace(flow=state.flow.alloc(len(choices).bit_length()))
    while True:
        i = state.flow.get(state.flow.cursor)

        if i >= len(choices):
            assert not state.flow.backtracking()
            return err(BacktrackException())

        funcresult_result = parse_generator(
            value, choices[i], state=state, config=config, session=session
        )

        if funcresult_result.is_ok():
            return funcresult_result

        if i + 1 == len(choices):
            return funcresult_result

        state = state.replace(flow=state.flow.forget_subsequent(state.flow.cursor).increment())
