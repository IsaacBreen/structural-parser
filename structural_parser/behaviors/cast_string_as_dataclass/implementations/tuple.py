from __future__ import annotations

import typing
from typing import Any
from typing import Generator
from typing import Type

from typing_inspect import is_tuple_type

from structural_parser.behaviors.cast_string_as_dataclass.generators.repeat import (
    repeat_cast,
)
from structural_parser.behaviors.cast_string_as_dataclass.generators.sequential import (
    sequential_cast,
)
from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import (
    combinators,
)
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.typing import T
from structural_parser.utils.typing import U


@combinators.register
class TupleSequence(Combinator):
    def identify(value: Any) -> bool:
        return is_tuple_type(value) and Ellipsis not in typing.get_args(value)

    def get_args(self: tuple[Combinator, ...]) -> tuple[Combinator, ...]:
        return typing.get_args(self)

    def evolve_type(self, *arguments: Combinator) -> Type[tuple[Combinator, ...]]:
        return tuple[arguments]

    def init(self, arguments) -> Generator[tuple[U, ...], None, None]:
        yield tuple(arguments)

    def generate_casts(
        value: str | String,
        *tos: T,
        state: State = State(),
        config: Config = Config(),
        session: Session,
    ) -> Generator[Result[U], None, None]:
        return sequential_cast(value, *tos, state=state, config=config, session=session)


@combinators.register
class TupleRepeat(Combinator):
    def identify(value: Any) -> bool:
        return is_tuple_type(value) and Ellipsis in typing.get_args(value)

    def get_args(self) -> tuple[Combinator]:
        return (typing.get_args(self)[0],)

    def evolve_type(self, *arguments: Combinator):
        assert len(arguments) == 1
        return tuple[arguments[0], ...]

    def init(self, arguments):
        yield tuple(arguments)

    def generate_casts(
        value: str | String,
        *tos: T,
        state: State = State(),
        config: Config = Config(),
        session: Session,
    ) -> Generator[Result[U], None, None]:
        assert len(tos) == 1
        return repeat_cast(value, *tos, state=state, config=config, session=session)
