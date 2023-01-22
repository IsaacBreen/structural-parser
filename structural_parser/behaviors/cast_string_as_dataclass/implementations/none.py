from __future__ import annotations

from types import NoneType
from typing import Generator
from typing import Type

from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import combinators
from structural_parser.behaviors.cast_string_as_dataclass.special_types import RegisteredNode
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Impl
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String


@combinators.register
class NoneTypeCombinator(Combinator, Impl):
    @staticmethod
    def __target_check__(cls: type) -> bool:
        return cls is NoneType

    @staticmethod
    def get_args(cls) -> tuple[()]:
        return ()

    @staticmethod
    def evolve_type(cls, *arguments: Type[Combinator | RegisteredNode]):
        return NoneType

    @staticmethod
    def init(cls, arguments):
        yield None

    @staticmethod
    def generate_casts(
        cls,
        value: str | String,
        *,
        state: State = State(),
        config: Config = Config(),
        session: Session,
    ) -> Generator[Result, None, None]:
        yield Result(value=None, leftover=value)
