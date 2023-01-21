from __future__ import annotations

from typing import Generator
from typing import Type

from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import combinators
from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import terminals
from structural_parser.behaviors.cast_string_as_dataclass.special_types import RegisteredNode
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String


def structural_string_cast_generator(
    value: str | String,
    to: Type[Combinator | Terminal | RegisteredNode],
    *,
    state: State,
    config: Config,
    session: Session
) -> Generator[Result, None, None]:
    if not isinstance(to, Combinator | Terminal):
        assert isinstance(to, RegisteredNode)
        if to in combinators:
            what_name_lol = combinators.get(to)
        else:
            what_name_lol = terminals.get(to)
    else:
        what_name_lol = to
    if issubclass(what_name_lol, Combinator):
        for result in what_name_lol.generate_casts(
                to,
                value,
                state=state,
                config=config,
                session=session,
        ):
            for initialised_value in what_name_lol.init(to, result.value):
                yield result.replace(value=initialised_value)
    elif issubclass(what_name_lol, Terminal):
        if len(state.left_inject) > 0:
            # If there are left injectors, they won't be happy if we don't use them. So, yield nothing and return.
            return
        else:
            yield from what_name_lol.generate_casts(
                to, value, state=state, config=config, session=session
            )
        # If no custom cast function is registered, raise an error
    else:
        raise TypeError(f"No cast function registered for type {what_name_lol!r}")
