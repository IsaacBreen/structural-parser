from __future__ import annotations

from abc import ABCMeta
from abc import abstractmethod
from typing import Any
from typing import Generator
from typing import Optional
from typing import TypeVar

from structural_parser.structures.config import Config
from structural_parser.structures.identifier import Identifier
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.funcresult import err
from structural_parser.structures.funcresult import ok
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.statefulstring import StatefulString
from structural_parser.utils.tree_util.registry import PrimitivizedNode

T = TypeVar("T")


class Combinator(metaclass=ABCMeta):
    """
    A protocol for combinator types.
    """

    id: Identifier

    def __post_init__(self):
        assert isinstance(self.id, Identifier)
        if hasattr(self, "args"):
            assert isinstance(self.args, tuple)

    @classmethod
    @abstractmethod
    def init(cls, args, *, config: Config) -> ~Generator[Any, Any, Any]:
        """
        Initialize a combinator with the given arguments.
        """

    @abstractmethod
    def generate_casts(
        self, value: str | StatefulString, *, state: State, config: Config, session: Session
    ) -> FuncResult[Result, Exception]:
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

    id: Identifier

    def __post_init__(self):
        assert isinstance(self.id, Identifier)
        if hasattr(self, "args"):
            assert isinstance(self.args, tuple)

    @staticmethod
    @abstractmethod
    def generate_casts(cls, value: str | StatefulString, *, state: State, config: Config, session: Session) -> FuncResult[Result, Exception]:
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
    def flatten(self) -> PrimitivizedNode:
        ...

    @staticmethod
    @abstractmethod
    def unflatten(node: PrimitivizedNode) -> ~Generator[Any, Any, Any]:
        ...

    @staticmethod
    @abstractmethod
    def convert(node: PrimitivizedNode, id: int) -> Combinator:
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
    def flatten(self) -> PrimitivizedNode:
        ...

    @staticmethod
    @abstractmethod
    def unflatten(node: PrimitivizedNode) -> ~Generator[Any, Any, Any]:
        ...

    @staticmethod
    @abstractmethod
    def convert(node: PrimitivizedNode, id: int) -> Combinator:
        """
        Convert into a combinator.
        """
