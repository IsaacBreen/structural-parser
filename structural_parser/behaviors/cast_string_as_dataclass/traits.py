from __future__ import annotations

from abc import ABCMeta
from abc import abstractmethod
from typing import Any
from typing import Generator
from typing import Optional
from typing import TypeVar

from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String

T = TypeVar("T")


class Combinator(metaclass=ABCMeta):
    """
    A protocol for combinator types.
    """

    @classmethod
    @abstractmethod
    def init(cls, args) -> ~Generator[Any, Any, Any]:
        """
        Initialize a combinator with the given arguments.
        """

    @abstractmethod
    def generate_casts(
        self, value: str | String, *, state: State, config: Config, session: Session
    ) -> Optional[Result]:
        """
        Cast a value to the combinator type.
        """

    def __eq__(self, other):
        return isinstance(other, type(self)) and self.id == other.id

    def __hash__(self):
        return hash(self.id)


class Terminal(metaclass=ABCMeta):
    """
    A protocol for terminal combinators.
    """

    @staticmethod
    @abstractmethod
    def generate_casts(cls, value: str | String, *, state: State, config: Config, session: Session) -> Optional[Result]:
        """
        Cast a value to the terminal type.
        """


class CombinatorConvertor(metaclass=ABCMeta):
    @staticmethod
    @abstractmethod
    def __target_check__(cls: type) -> bool:
        """
        Check if the given type is a target of this implementation.
        """

    @staticmethod
    @abstractmethod
    def init(cls, args) -> ~Generator[Any, Any, Any]:
        """
        Initialize a combinator with the given arguments.
        """

    @staticmethod
    @abstractmethod
    def convert(self) -> Combinator:
        """
        Convert into a combinator.
        """


class TerminalConvertor(metaclass=ABCMeta):
    @staticmethod
    @abstractmethod
    def __target_check__(cls: type) -> bool:
        """
        Check if the given type is a target of this implementation.
        """

    @staticmethod
    @abstractmethod
    def convert(self) -> Terminal:
        """
        Convert into a terminal.
        """

    @staticmethod
    @abstractmethod
    def init(self, args) -> T:
        """
        Convert into a terminal.
        """
