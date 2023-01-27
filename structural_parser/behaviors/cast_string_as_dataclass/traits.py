from __future__ import annotations

from abc import abstractmethod
from typing import Any
from typing import ClassVar
from typing import Generator
from typing import Literal
from typing import Optional
from typing import Protocol
from typing import Type
from typing import runtime_checkable

from structural_parser.behaviors.cast_string_as_dataclass.special_types import RegisteredNode
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String


@runtime_checkable
class Combinator(Protocol):
    """
    A protocol for combinator types.
    """

    # __node_behaviour__: ClassVar[Literal["choice", "sequence", "repeat"]]

    @staticmethod
    @abstractmethod
    def get_args(self) -> tuple[Combinator, ...]:
        """
        Extract a value from the combinator.
        """

    @staticmethod
    @abstractmethod
    def evolve_type(self, *args: Type[Combinator | RegisteredNode]):
        """
        Make a copy of the combinator with the given arguments.
        """

    @staticmethod
    @abstractmethod
    def init(cls, args) -> ~Generator[Any, Any, Any]:
        """
        Initialize a combinator with the given arguments.
        """

    @staticmethod
    @abstractmethod
    def generate_casts(cls, value: str | String, *, state: State, config: Config, session: Session) -> Optional[Result]:
        """
        Cast a value to the combinator type.
        """


@runtime_checkable
class Terminal(Protocol):
    """
    A protocol for terminal combinators.
    """

    # __node_behaviour__: ClassVar[Literal["literal", "regex"]]

    @staticmethod
    @abstractmethod
    def generate_casts(cls, value: str | String, *, state: State, config: Config, session: Session) -> Optional[Result]:
        """
        Cast a value to the terminal type.
        """


@runtime_checkable
class Impl(Protocol):
    @staticmethod
    def __target_check__(cls: type) -> bool:
        """
        Check if the given type is a target of this implementation.
        """


class CombinatorImpl(Combinator, Impl, Protocol):
    pass


class TerminalImpl(Terminal, Impl, Protocol):
    pass
