from __future__ import annotations

from typing import Type

from immutabledict import immutabledict

from structural_parser.behaviors.cast_string_as_dataclass.generators.core import structural_string_cast_generator
from structural_parser.behaviors.cast_string_as_dataclass.special_types import RegisteredNode
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.debug.profile.hit import hits


def sequential_cast(
    value: str | String,
    *tos: Type[Combinator | Terminal | RegisteredNode],
    state: State = State(),
    config: Config = Config(),
    session: Session,
) -> Result:
    if not tos:
        # Return an empty tuple if no types are provided
        return Result(value=(), leftover=value)
    else:
        result_first = structural_string_cast_generator(
            value, tos[0], state=state, config=config, session=session
        )

        if result_first is None:
            return

        if result_first.leftover != value:
            # The input has advanced, so we relax about of the left-recursion avoidance stuff.
            state_rest = state.replace(skip=(), left_inject=immutabledict())
        else:
            state_rest = state

        hits["sequential_cast calls sequential_cast"] += 1
        result_rest = sequential_cast(
            result_first.leftover,
            *tos[1:],
            state=state_rest,
            config=config,
            session=session,
        )
        if result_rest is None:
            return
        else:
            return Result(
                value=(result_first.value, *result_rest.value),
                leftover=result_rest.leftover,
            )
