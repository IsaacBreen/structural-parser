from __future__ import annotations

from types import NoneType
from typing import Any
from typing import Generator
from typing import Type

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
class NoneTypeCombinator(Combinator):
    def identify(value: Any) -> bool:
        return value is NoneType

    def get_args(self: Type[NoneType]) -> tuple[()]:
        return ()

    def evolve_type(self, *arguments: Combinator) -> Type[NoneType]:
        return NoneType

    def init(self, arguments):
        yield None

    def generate_casts(
        value: str | String,
        *tos: T,
        state: State = State(),
        config: Config = Config(),
        session: Session,
    ) -> Generator[Result[U], None, None]:
        yield Result(value=None, leftover=value)
