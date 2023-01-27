from __future__ import annotations

import typing
from typing import Any
from typing import ClassVar
from typing import Generator
from typing import Literal
from typing import Optional
from typing import Type

from typing_inspect import is_tuple_type

from structural_parser.behaviors.cast_string_as_dataclass.generators.repeat import repeat_cast
from structural_parser.behaviors.cast_string_as_dataclass.generators.sequential import sequential_cast
from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import combinators
from structural_parser.behaviors.cast_string_as_dataclass.special_types import RegisteredNode
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Impl
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.debug.profile.hit import hits


@combinators.register
class TupleSequence(Combinator, Impl):
    __node_behaviour__: ClassVar[Literal["sequence", "choice", "repeat"]] = "sequence"

    @staticmethod
    def __target_check__(cls: Any) -> bool:
        return is_tuple_type(cls) and Ellipsis not in typing.get_args(cls)

    @staticmethod
    def get_args(cls) -> tuple[Combinator, ...]:
        hits["get tuple sequence args"] += 1
        return typing.get_args(cls)

    @staticmethod
    def evolve_type(cls, *arguments: Type[Combinator | RegisteredNode]):
        return tuple[arguments]

    @staticmethod
    def init(cls, args) -> ~Generator[Any, Any, Any]:
        return tuple(args)

    @staticmethod
    def generate_casts(cls, value: str | String, *, state: State, config: Config, session: Session) -> Optional[Result]:
        return sequential_cast(value, *TupleSequence.get_args(cls), state=state, config=config, session=session)


@combinators.register
class TupleRepeat(Combinator, Impl):
    __node_behaviour__: ClassVar[Literal["sequence", "choice", "repeat"]] = "repeat"

    @staticmethod
    def __target_check__(cls: type) -> bool:
        return is_tuple_type(cls) and Ellipsis in typing.get_args(cls)

    @staticmethod
    def get_args(cls) -> tuple[Combinator]:
        hits["get tuple repeat args"] += 1
        return typing.get_args(cls)[0],

    @staticmethod
    def evolve_type(cls, *arguments: Type[Combinator | RegisteredNode]):
        assert len(arguments) == 1
        return tuple[arguments[0], ...]

    @staticmethod
    def init(cls, args) -> ~Generator[Any, Any, Any]:
        return tuple(args)

    @staticmethod
    def generate_casts(cls, value: str | String, *, state: State, config: Config, session: Session) -> Optional[Result]:
        return repeat_cast(value, *TupleRepeat.get_args(cls), state=state, config=config, session=session)
