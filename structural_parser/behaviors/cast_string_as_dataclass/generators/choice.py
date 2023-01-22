from __future__ import annotations

from typing import Generator
from typing import Type

from structural_parser.behaviors.cast_string_as_dataclass.generators.core import structural_string_cast_generator
from structural_parser.behaviors.cast_string_as_dataclass.special_types import RegisteredNode
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import ParseArgs
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.debug.profile.hit import hits


def choice_cast(
    value: str | String,
    *choices: Type[Combinator | Terminal | RegisteredNode],
    state: State = State(),
    config: Config = Config(),
    session: Session,
) -> Generator[Result, None, None]:
    if ParseArgs(value, choices) in state.skip:
        return
    elif ParseArgs(value, choices) in state.left_inject:
        yield state.left_inject[ParseArgs(value, choices)]
        return
    state_nonrecursive = state.replace(skip=(*state.skip, ParseArgs(value, choices)))
    for result_nonrecursive in choice_cast_naive(
            value, *choices, state=state_nonrecursive, config=config, session=session
    ):
        state_recursive = state.replace(
            left_inject=state.left_inject
                        | {ParseArgs(value, choices): result_nonrecursive}
        )
        yield from choice_cast_recursive(
            value, *choices, state=state_recursive, config=config, session=session
        )
        yield result_nonrecursive


def choice_cast_recursive(
    value: str | String,
    *choices: Type[Combinator | Terminal | RegisteredNode],
    state: State,
    config: Config,
    session: Session
) -> Generator[Result, None, None]:
    for result in choice_cast_naive(
            value, *choices, state=state, config=config, session=session
    ):
        # If the result is the same as the injected result, we don't need to yield it (the caller will do so).
        if result.leftover == state.left_inject[ParseArgs(value, choices)].leftover:
            continue
        state_recursive = state.replace(
            left_inject=state.left_inject | {ParseArgs(value, choices): result}
        )
        yield from choice_cast_recursive(
            value, *choices, state=state_recursive, config=config, session=session
        )
        yield result


def choice_cast_naive(
    value: str | String,
    *choices: Type[Combinator | Terminal | RegisteredNode],
    state: State = State(),
    config: Config = Config(),
    session: Session,
) -> Generator[Result, None, None]:
    for choice in choices:
        hits["choice_cast_naive calls structural_string_cast_generator"] += 1
        yield from structural_string_cast_generator(
            value, choice, state=state, config=config, session=session
        )
