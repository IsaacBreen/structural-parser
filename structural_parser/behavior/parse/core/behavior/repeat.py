from __future__ import annotations

from typing import Any
from typing import TYPE_CHECKING

from structural_parser.behavior.parse.core.behavior.backtrack import Parser
from structural_parser.behavior.parse.core.behavior.backtrack import StateStep
from structural_parser.behavior.parse.core.behavior.backtrack import ValueStep
from structural_parser.behavior.parse.core.behavior.backtrack import recurse_with_initial_value
from structural_parser.behavior.parse.core.behavior.core import parse_generator
from structural_parser.behavior.parse.core.structures.base_classes import Combinator
from structural_parser.behavior.parse.core.structures.base_classes import Terminal
from structural_parser.behavior.parse.core.structures.other.config import Config
from structural_parser.behavior.parse.core.structures.other.result import Result
from structural_parser.behavior.parse.core.structures.other.session import Session
from structural_parser.behavior.parse.core.structures.other.state import State
from structural_parser.behavior.parse.core.structures.other.statefulstring import StatefulString
from structural_parser.structures.funcresult import FuncResult


def state_step(*_, state: State, result: Result, **__) -> State:
    return state.replace(flow=result.flow)


def value_step(*_, result: Result, **__) -> str | StatefulString:
    return result.leftover


def combine_result_values(*values: Any) -> Any:
    return values


def repeat_parse(
    value: str | StatefulString,
    to_repeat: Combinator | Terminal,
    *,
    state: State,
    config: Config,
    session: Session,
) -> FuncResult[Result, Exception]:
    if TYPE_CHECKING:
        assert isinstance(parse_generator, Parser)
        assert isinstance(state_step, StateStep)
        assert isinstance(value_step, ValueStep)

    return recurse_with_initial_value(
        value,
        to_repeat,
        state=state,
        config=config,
        session=session,
        state_step=state_step,
        value_step=value_step,
        combine_result_values=combine_result_values,
        parsefn=parse_generator,
        greedy=True,
    )
