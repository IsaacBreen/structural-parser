from __future__ import annotations

from typing import Generator

from immutabledict import immutabledict

from structural_parser.behaviors.cast_string_as_dataclass.generators.core import (
    structural_string_cast_generator,
)
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.typing import T


def sequential_cast(
    value: str | String,
    *tos: T,
    state: State = State(),
    config: Config = Config(),
    session: Session,
) -> Generator[Result[tuple], None, None]:
    """
    This function applies the casting process sequentially on the input value using the provided objects and configuration.

    :param value: The input string to be cast.
    :param tos: The objects to cast the input to, in sequence.
    :param state: The parent state.
    :param config: The configuration to use for the casting process.
    :return: A generator yielding a Result containing the cast value and leftover string.
    """
    if not tos:
        # Return an empty tuple if no types are provided
        yield Result(value=(), leftover=value)
    else:
        for result_first in structural_string_cast_generator(
                value, tos[0], state=state, config=config, session=session
        ):
            if result_first.leftover != value:
                # The input has advanced, so we can get rid of the left-recursion stuff.
                state_rest = state.replace(skip=(), left_inject=immutabledict())
            else:
                state_rest = state
            for result_rest in sequential_cast(
                    result_first.leftover,
                    *tos[1:],
                    state=state_rest,
                    config=config,
                    session=session,
            ):
                yield Result(
                    value=(result_first.value, *result_rest.value),
                    leftover=result_rest.leftover,
                )
