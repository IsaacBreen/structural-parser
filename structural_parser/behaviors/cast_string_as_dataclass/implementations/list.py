from __future__ import annotations

import typing
from typing import Any
from typing import ClassVar
from typing import Generator
from typing import List
from typing import Literal
from typing import Optional
from typing import get_origin

from structural_parser.behaviors.cast_string_as_dataclass.generators.repeat import repeat_cast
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
class ListRepeat(Combinator, Impl):
    __node_behaviour__: ClassVar[Literal["sequence", "choice", "repeat"]] = "repeat"

    @staticmethod
    def __target_check__(cls: type) -> bool:
        return get_origin(cls) in (list, List)

    @staticmethod
    def get_args(cls) -> tuple[Combinator]:
        hits["get list args"] += 1
        return typing.get_args(cls)[0],

    @staticmethod
    def evolve_type(cls, *arguments: typing.Type[Combinator | RegisteredNode]):
        assert len(arguments) == 0
        return list[arguments[0]]

    @staticmethod
    def init(cls, args) -> ~Generator[Any, Any, Any]:
        return list(args)

    @staticmethod
    def generate_casts(cls, value: str | String, *, state: State, config: Config, session: Session) -> Optional[Result]:
        return repeat_cast(value, *ListRepeat.get_args(cls), state=state, config=config, session=session)
