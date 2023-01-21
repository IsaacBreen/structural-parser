from __future__ import annotations

import typing
from typing import Any
from typing import Generator
from typing import Union

from typing_inspect import is_union_type

from structural_parser.behaviors.cast_string_as_dataclass.generators.choice import (
    choice_cast,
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
class UnionChoice(Combinator):
    def identify(value: Any) -> bool:
        return is_union_type(value)

    def get_args(self) -> tuple[Combinator, ...]:
        return typing.get_args(self)

    def evolve_type(self, *arguments: Combinator):
        return Union[arguments]

    def init(self, argument):
        yield argument

    def generate_casts(
        value: str | String,
        *tos: T,
        state: State = State(),
        config: Config = Config(),
        session: Session,
    ) -> Generator[Result[U], None, None]:
        return choice_cast(value, *tos, state=state, config=config, session=session)
