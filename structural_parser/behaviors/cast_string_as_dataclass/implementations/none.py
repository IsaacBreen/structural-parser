from __future__ import annotations

from types import NoneType
from typing import ClassVar
from typing import Literal
from typing import Optional

from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import terminals
from structural_parser.behaviors.cast_string_as_dataclass.traits import Impl
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String


@terminals.register
class NoneTypeCombinator(Terminal, Impl):
    __node_behaviour__: ClassVar[Literal["literal", "regex", "none"]] = "none"

    @staticmethod
    def __target_check__(cls: type) -> bool:
        return cls is NoneType

    @staticmethod
    def generate_casts(cls, value: str | String, *, state: State, config: Config, session: Session) -> Optional[Result]:
        return Result(value=None, leftover=value, flow=state.flow)
