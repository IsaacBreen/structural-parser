from __future__ import annotations

import typing
from typing import Generator
from typing import Literal

from typing_inspect import is_literal_type

from structural_parser.behaviors.cast_string_as_dataclass.generators.choice import choice_cast
from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import combinators
from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import terminals
from structural_parser.behaviors.cast_string_as_dataclass.implementations.typing import RegisteredNode
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Impl
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String


@terminals.register
class LiteralLiteral(Terminal, Impl):
    @staticmethod
    def __target_check__(cls: type) -> bool:
        return is_literal_type(cls) and len(typing.get_args(cls)) == 1

    def generate_casts(
        self,
        value: str | String,
        *,
        state: State = State(),
        config: Config = Config(),
        session: Session,
    ) -> Generator[Result, None, None]:
        # Get the literal type's value
        literal = typing.get_args(self)[0]
        # Yield the result if the value starts with the literal
        if value.startswith(literal):
            yield Result(
                value=str(value[: len(literal)]),
                leftover=value[len(literal):],
            )
        else:
            # Register a mismatch
            session.register_mismatch(leftover=value, expected=self)


@combinators.register
class LiteralChoice(Combinator, Impl):
    @staticmethod
    def __target_check__(cls: type) -> bool:
        return is_literal_type(cls) and len(typing.get_args(cls)) > 1

    def get_args(value) -> tuple[Combinator, ...]:
        return tuple(Literal[argument] for argument in typing.get_args(value))  # type: ignore

    def evolve_type(value, *arguments: typing.Type[Combinator | RegisteredNode]):
        return Literal[arguments]  # type: ignore

    def init(value, arguments):
        assert len(arguments) == 1
        yield arguments[0]

    def generate_casts(
        self,
        value: str | String,
        *,
        state: State = State(),
        config: Config = Config(),
        session: Session,
    ) -> Generator[Result, None, None]:
        return choice_cast(value, *self.get_args(), state=state, config=config, session=session)
