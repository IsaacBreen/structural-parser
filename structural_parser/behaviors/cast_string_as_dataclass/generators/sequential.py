from __future__ import annotations

from typing import Any
from typing import TYPE_CHECKING

from structural_parser.behaviors.cast_string_as_dataclass.generators.backtrack import Caster
from structural_parser.behaviors.cast_string_as_dataclass.generators.backtrack import StateStep
from structural_parser.behaviors.cast_string_as_dataclass.generators.backtrack import ValueStep
from structural_parser.behaviors.cast_string_as_dataclass.generators.backtrack import persist_until_all_satisfied
from structural_parser.behaviors.cast_string_as_dataclass.generators.core import structural_string_cast_generator
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.statefulstring import StatefulString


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


def sequential_cast(
    value: str | StatefulString,
    *tos: Combinator | Terminal,
    state: State,
    config: Config,
    session: Session,
) -> FuncResult[Result, Exception]:
    if TYPE_CHECKING:
        assert isinstance(structural_string_cast_generator, Caster)
        assert isinstance(state_step, StateStep)
        assert isinstance(value_step, ValueStep)

    return persist_until_all_satisfied(
        value,
        *tos,
        cast=structural_string_cast_generator,
        state=state,
        config=config,
        session=session,
        state_step=state_step,
        value_step=value_step,
        combine_result_values=combine_result_values,
    )
