from __future__ import annotations

from abc import ABCMeta
from abc import abstractmethod
from typing import Any
from typing import Generator
from typing import TYPE_CHECKING
from typing import TypeVar

if TYPE_CHECKING:
    from structural_parser.behavior.parse.core.structures.other.config import Config
    from structural_parser.behavior.parse.core.structures.other.result import Result
    from structural_parser.behavior.parse.core.structures.other.session import Session
    from structural_parser.behavior.parse.core.structures.other.state import State
    from structural_parser.behavior.parse.core.structures.other.statefulstring import StatefulString
    from structural_parser.structures.funcresult import FuncResult
    from structural_parser.structures.identifier import Identifier

T = TypeVar("T")


class Combinator(metaclass=ABCMeta):
    """
    A protocol for combinator types.
    """

    id: Identifier

    @classmethod
    @abstractmethod
    def init(cls, args, *, config: Config) -> ~Generator[Any, Any, Any]:
        """
        Initialize a combinator with the given arguments.
        """

    @abstractmethod
    def parse_generator(
        self, value: str | StatefulString, *, state: State, config: Config, session: Session
    ) -> FuncResult[Result, Exception]:
        """
        Cast a value to the combinator type.
        """

    @abstractmethod
    def is_terminal(self, *, config: Config) -> bool:
        return False

    def __eq__(self, other):
        return isinstance(other, type(self)) and self.id == other.id

    def __hash__(self):
        return hash(self.id)


class Terminal(Combinator, metaclass=ABCMeta):
    """
    A protocol for terminal combinators.
    """

    def is_terminal(self, *, config: Config) -> bool:
        return True


