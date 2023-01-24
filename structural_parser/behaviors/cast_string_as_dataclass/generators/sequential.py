from __future__ import annotations

from typing import Optional
from typing import Type

from immutabledict import immutabledict

from structural_parser.behaviors.cast_string_as_dataclass.generators.backtrack import persist_until_both_satisfied
from structural_parser.behaviors.cast_string_as_dataclass.generators.core import structural_string_cast_generator
from structural_parser.behaviors.cast_string_as_dataclass.special_types import RegisteredNode
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String


def sequential_cast(
    value: str | String,
    *tos: Type[Combinator | Terminal | RegisteredNode],
    state: State = State(),
    config: Config = Config(),
    session: Session,
) -> Optional[Result]:
    if len(tos) == 0:
        # Return an empty tuple if no types are provided
        return Result(value=(), leftover=value, leftover_choice_instructions=state.choice_instructions)
    elif len(tos) == 1:
        result = structural_string_cast_generator(value, tos[0], state=state, config=config, session=session)
        if result is None:
            return
        return result.replace(value=(result.value,))
    else:

        def state_step(state: State, result: Result) -> State:
            state_rest = state.replace(choice_instructions=result.leftover_choice_instructions)
            if result.leftover != value:
                # The input has advanced, so we relax the left-recursion avoidance stuff.
                state_rest = state_rest.replace(skip=(), left_inject=immutabledict())
            return state_rest

        def value_step(value: str | String, result: Result) -> str | String:
            return result.leftover

        def cast1(value, *, state: State) -> Optional[Result]:
            return structural_string_cast_generator(value, tos[0], state=state, config=config, session=session)

        def cast2(value, *, state: State) -> Optional[Result]:
            return sequential_cast(value, *tos[1:], state=state, config=config, session=session)

        results = persist_until_both_satisfied(
            value,
            cast1,
            cast2,
            state=state,
            state_step=state_step,
            value_step=value_step,
        )

        if results is None:
            return

        result1, result_rest = results
        assert 1 + len(result_rest.value) == len(tos)
        return result_rest.replace(
            value=(result1.value, *result_rest.value),
            choice_record=(*result_rest.choice_record, *result1.choice_record)
        )
