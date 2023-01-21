from __future__ import annotations

import typing
from typing import Any
from typing import Generator
from typing import List
from typing import get_origin

from structural_parser.behaviors.cast_string_as_dataclass.generators.repeat import (
    repeat_cast,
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
class ListRepeat(Combinator):
    def identify(value: Any) -> bool:
        return get_origin(value) in (list, List)

    def get_args(self) -> tuple[Combinator]:
        return (typing.get_args(self)[0],)

    def evolve_type(self, *arguments: Combinator):
        assert len(arguments) == 0
        return list[arguments[0]]

    def init(self, arguments):
        yield list(arguments)

    def generate_casts(
        value: str | String,
        *tos: T,
        state: State = State(),
        config: Config = Config(),
        session: Session,
    ) -> Generator[Result[U], None, None]:
        assert len(tos) == 1
        return repeat_cast(value, *tos, state=state, config=config, session=session)
