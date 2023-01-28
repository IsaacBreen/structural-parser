from __future__ import annotations

import typing
from typing import Any
from typing import ClassVar
from typing import Generator
from typing import Literal
from typing import Optional

from typing_inspect import is_literal_type

from structural_parser.behaviors.cast_string_as_dataclass.generators.choice import choice_cast
from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import combinators
from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import terminals
from structural_parser.behaviors.cast_string_as_dataclass.special_types import RegisteredNode
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Impl
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.debug.profile.hit import hits


@terminals.register
class LiteralLiteral(Terminal, Impl):
    __node_behaviour__: ClassVar[Literal["literal", "regex"]] = "literal"

    @staticmethod
    def __target_check__(cls: type) -> bool:
        return is_literal_type(cls) and len(typing.get_args(cls)) == 1

    @staticmethod
    def generate_casts(cls, value: str | String, *, state: State, config: Config, session: Session) -> Optional[Result]:
        # Get the literal type's value
        literal = typing.get_args(cls)[0]
        # Return the result if the value starts with the literal
        if value.startswith(literal):
            hits["literal match"] += 1
            return Result(
                value=str(value[: len(literal)]),
                leftover=value[len(literal):],
                flow=state.flow,
            )
        else:
            # Register a mismatch
            session.register_mismatch(leftover=value, expected=cls)
            hits["literal mismatch"] += 1
            return


@combinators.register
class LiteralChoice(Combinator, Impl):
    __node_behaviour__: ClassVar[Literal["sequence", "choice", "repeat"]] = "choice"

    @staticmethod
    def __target_check__(cls: type) -> bool:
        return is_literal_type(cls) and len(typing.get_args(cls)) > 1

    @staticmethod
    def get_args(cls) -> tuple[Combinator, ...]:
        hits["get literal choice args"] += 1
        return tuple(Literal[argument] for argument in typing.get_args(cls))  # type: ignore

    @staticmethod
    def evolve_type(cls, *arguments: typing.Type[Combinator | RegisteredNode]):
        return Literal[arguments]  # type: ignore

    @staticmethod
    def init(cls, args) -> ~Generator[Any, Any, Any]:
        assert isinstance(args, tuple)
        assert len(args) == 1
        return args[0]

    @staticmethod
    def generate_casts(cls, value: str | String, *, state: State, config: Config, session: Session) -> Optional[Result]:
        return choice_cast(value, *LiteralChoice.get_args(cls), state=state, config=config, session=session)
