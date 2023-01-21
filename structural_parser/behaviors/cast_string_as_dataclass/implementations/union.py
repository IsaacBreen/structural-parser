from __future__ import annotations

import typing
from typing import Generator
from typing import Union

from typing_inspect import is_union_type

from structural_parser.behaviors.cast_string_as_dataclass.generators.choice import choice_cast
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
class UnionChoice(Combinator, Impl):
    @staticmethod
    def __target_check__(cls: type) -> bool:
        return is_union_type(cls)

    def get_args(self) -> tuple[Combinator, ...]:
        return typing.get_args(self)

    def evolve_type(self, *arguments: typing.Type[Combinator | RegisteredNode]):
        return Union[arguments]

    def init(self, arguments):
        yield arguments

    def generate_casts(
        self,
        value: str | String,
        *,
        state: State = State(),
        config: Config = Config(),
        session: Session,
    ) -> Generator[Result, None, None]:
        return choice_cast(value, *UnionChoice.get_args(self), state=state, config=config, session=session)
