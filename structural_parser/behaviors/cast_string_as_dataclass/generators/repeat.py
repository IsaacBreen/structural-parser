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


def repeat_cast(
    value: str | String,
    to_repeat: T,
    *,
    state: State = State(),
    config: Config = Config(),
    session: Session,
) -> Generator[Result[tuple], None, None]:
    """
    This function applies the casting process repeatedly on the input value using the provided object to repeat and configuration.

    :param value: The input string to be cast.
    :param to_repeat: The object to repeat the casting process on.
    :param state: The parent state.
    :param config: The configuration to use for the casting process.
    :return: A generator yielding a Result containing the cast value and leftover string.
    """
    for result_first in structural_string_cast_generator(
            value, to_repeat, state=state, config=config, session=session
    ):
        if result_first.leftover == value:
            # If the leftover string is the same as the input string, there's no point in repeating.
            continue
        else:
            # The input has advanced, so we can get rid of the left-recursion stuff.
            state_rest = state.replace(skip=(), left_inject=immutabledict())
            for result_rest in repeat_cast(
                    result_first.leftover,
                    to_repeat,
                    state=state_rest,
                    config=config,
                    session=session,
            ):
                yield Result(
                    value=(result_first.value, *result_rest.value),
                    leftover=result_rest.leftover,
                )
    yield Result(value=(), leftover=value)
