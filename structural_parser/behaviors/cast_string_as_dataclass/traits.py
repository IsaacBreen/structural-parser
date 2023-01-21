from __future__ import annotations

from abc import abstractmethod
from typing import Any
from typing import Generator
from typing import Protocol
from typing import runtime_checkable

from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.typing import T
from structural_parser.utils.typing import U


@runtime_checkable
class Combinator(Protocol):
    """
    A protocol for combinator types.
    """

    @abstractmethod
    def identify(value: Any) -> bool:
        """
        Check if a value is an instance of the combinator.
        """

    @abstractmethod
    def get_args(self: T) -> tuple[Combinator, ...]:
        """
        Extract a value from the combinator.
        """

    @abstractmethod
    def evolve_type(self, *args: Combinator) -> T:
        """
        Make a copy of the combinator with the given arguments.
        """

    @abstractmethod
    def init(self, args) -> Generator:
        """
        Initialize a combinator with the given arguments.
        """

    @abstractmethod
    def generate_casts(
        value: str | String,
        *tos: T,
        state: State = State(),
        config: Config = Config(),
        session: Session,
    ) -> Generator[Result[U], None, None]:
        """
        Cast a value to the combinator type.
        """


@runtime_checkable
class Terminal(Protocol):
    """
    A protocol for terminal combinators.
    """

    @abstractmethod
    def identify(self: Any) -> bool:
        """
        Identify the terminal.
        """

    @abstractmethod
    def generate_casts(
        value: str | String,
        to: T,
        *,
        state: State = State(),
        config: Config = Config(),
        session: Session,
    ) -> Generator[Result[U], None, None]:
        """
        Cast a value to the terminal type.
        """
