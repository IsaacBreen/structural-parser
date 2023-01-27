from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from typing import ClassVar
from typing import Generator
from typing import Literal
from typing import Optional
from typing import Type

from structural_parser.behaviors import choice_cast
from structural_parser.behaviors import repeat_cast
from structural_parser.behaviors.cast_string_as_dataclass.proxy_nodes.postponed_init import PostponedInit
from structural_parser.behaviors.cast_string_as_dataclass.special_types import RegisteredNode
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String


@dataclass(frozen=False)
class ChoiceProxy(Combinator):
    id: int
    args: tuple[Combinator, ...]
    __node_behaviour__: ClassVar[Literal["sequence", "choice", "repeat"]] = "choice"

    def get_args(self) -> tuple[Combinator, ...]:
        return self.args

    @staticmethod
    def evolve_type(self, *args: Type[Combinator | RegisteredNode]):
        return ChoiceProxy(*args)

    def init(self, args) -> ~Generator[Any, Any, Any]:
        assert len(args) == 1
        yield PostponedInit(id=self.id, args=args[0])

    def generate_casts(
        self, value: str | String, *, state: State, config: Config, session: Session
    ) -> Optional[Result]:
        return choice_cast(value, *self.args, state=state, config=config, session=session)


@dataclass(frozen=False)
class RepeatProxy(Combinator):
    id: int
    args: tuple[Combinator, ...]
    __node_behaviour__: ClassVar[Literal["sequence", "choice", "repeat"]] = "repeat"

    def get_args(self) -> tuple[Combinator, ...]:
        return self.args

    @staticmethod
    def evolve_type(self, *args: Type[Combinator | RegisteredNode]):
        return RepeatProxy(*args)

    def init(self, args) -> ~Generator[Any, Any, Any]:
        assert len(args) == 1
        yield PostponedInit(id=self.id, args=args[0])

    def generate_casts(
        self, value: str | String, *, state: State, config: Config, session: Session
    ) -> Optional[Result]:
        return repeat_cast(value, *self.args, state=state, config=config, session=session)