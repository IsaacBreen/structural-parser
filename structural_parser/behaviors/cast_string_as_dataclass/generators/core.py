from __future__ import annotations

from typing import Generator

from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import (
    combinators,
)
from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import (
    terminals,
)
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.typing import T


def structural_string_cast_generator(
    value: str | String, to: T, *, state: State, config: Config, session: Session
) -> Generator[Result[T], None, None]:
    """
    Casts a value to a target type using a provided configuration.

    :param value: The value to be cast.
    :param to: The target type.
    :param state: The parent state.
    :param config: The configuration to use for the casting process.
    :return: A generator yielding a Result containing the cast value and leftover string.
    """

    if to in terminals:
        if len(state.left_inject) > 0:
            # If there are left injectors, they won't be happy if we don't use them. So, yield nothing and return.
            return
        else:
            yield from terminals.generate_casts(
                value, to, state=state, config=config, session=session
            )
    elif to in combinators:
        for result in combinators.generate_casts(
                value,
                to,
                *combinators.get_args(to),
                state=state,
                config=config,
                session=session,
        ):
            for initialised_value in combinators.init(to, result.value):
                yield result.replace(value=initialised_value)
    else:
        # If no custom cast function is registered, raise an error
        raise TypeError(f"No cast function registered for type {to!r}")
