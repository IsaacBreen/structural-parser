from __future__ import annotations

from typing import Any
from typing import TYPE_CHECKING

from structural_parser.behavior.parse.core.behavior.backtrack import Parser
from structural_parser.behavior.parse.core.behavior.backtrack import StateStep
from structural_parser.behavior.parse.core.behavior.backtrack import ValueStep
from structural_parser.behavior.parse.core.behavior.backtrack import persist_until_all_satisfied
from structural_parser.behavior.parse.core.behavior.core import parse_generator
from structural_parser.behavior.parse.core.structures.base_classes import Combinator
from structural_parser.behavior.parse.core.structures.other.config import Config
from structural_parser.behavior.parse.core.structures.other.result import Result
from structural_parser.behavior.parse.core.structures.other.session import Session
from structural_parser.behavior.parse.core.structures.other.state import State
from structural_parser.behavior.parse.core.structures.other.statefulstring import StatefulString
from structural_parser.structures.funcresult import FuncResult
from structural_parser.utils.debug.profile.hit import hits


def state_step(value: str | StatefulString, *_, state: State, result: Result, **__) -> State:
    state = state.replace(flow=result.flow)
    if result.leftover != value:
        # The input has advanced, so we relax the left-recursion avoidance stuff.
        state = state.replace(skip=(), left_inject=None)
    return state


def value_step(*_, result: Result, **__) -> str | StatefulString:
    return result.leftover


def combine_result_values(*values: Any) -> Any:
    return values


def sequential_parse(
    value: str | StatefulString,
    *tos: Combinator,
    state: State,
    config: Config,
    session: Session,
) -> FuncResult[Result, Exception]:
    hits["Call: sequential_parse"] += 1

    if TYPE_CHECKING:
        assert isinstance(parse_generator, Parser)
        assert isinstance(state_step, StateStep)
        assert isinstance(value_step, ValueStep)

    return persist_until_all_satisfied(
        value,
        *tos,
        parsefn=parse_generator,
        state=state,
        config=config,
        session=session,
        state_step=state_step,
        value_step=value_step,
        combine_result_values=combine_result_values,
    )
