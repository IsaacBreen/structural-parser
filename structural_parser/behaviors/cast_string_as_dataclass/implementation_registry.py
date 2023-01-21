from __future__ import annotations
from __future__ import annotations
from __future__ import annotations
from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field
from typing import Generator
from typing import Type

from cachetools import cached

from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.typing import U


@dataclass(frozen=True, slots=True)
class CombinatorRegistry:
    """
    A registry of combinators.
    """

    methods: list[Type[Combinator]] = field(default_factory=list)

    @cached(cache={}, key=lambda self, value: value)
    def get(self, combinator: Type[Combinator]) -> Type[Combinator]:
        """
        Get a combinator from the registry.
        """
        for method in self.methods:
            if method.identify(combinator):
                return method
        raise ValueError(f"Unsupported combinator: {combinator}")

    @cached(cache={}, key=lambda self, combinator: combinator)
    def __contains__(self, combinator: Type[Combinator]) -> bool:
        """
        Check if a combinator is in the registry.
        """
        return any(method.identify(combinator) for method in self.methods)

    @cached(cache={}, key=lambda self, value: value)
    def get_args(self, combinator: Combinator) -> tuple[Combinator, ...]:
        """
        Get the arguments of a combinator.
        """
        return self.get(combinator).get_args(combinator)

    @cached(cache={}, key=lambda self, *args: args)
    def evolve_type(self, combinator: Combinator, *new_args: Combinator) -> Combinator:
        """
        Evolve a combinator with new arguments.
        """
        return self.get(combinator).evolve_type(combinator, *new_args)

    def init(self, combinator: Combinator, args) -> Generator:
        """
        Initialize a combinator.
        """
        return self.get(combinator).init(combinator, args)

    def generate_casts(
        self,
        value: str | String,
        combinator: Combinator,
        *tos: Combinator,
        state: State = State(),
        config: Config = Config(),
        session: Session
    ) -> Generator[Result[U], None, None]:
        """
        Generate casts for a combinator.
        """
        return self.get(combinator).generate_casts(value, *tos, state=state, config=config, session=session)

    def register(self, combinator: Combinator) -> Combinator:
        """
        Register a combinator.
        """
        self.methods.append(combinator)
        # Reset the caches
        # self.get.cache_clear()
        # self.__contains__.cache_clear()
        # self.get_args.cache_clear()
        # self.evolve_type.cache_clear()
        return combinator


@dataclass(frozen=True, slots=True)
class TerminalRegistry:
    """
    A registry of terminal.
    """

    methods: list[Type[Terminal]] = field(default_factory=list)

    @cached(cache={}, key=lambda self, value: value)
    def get(self, terminal: Type[Terminal]) -> Type[Terminal]:
        """
        Get a terminal from the registry.
        """
        for method in self.methods:
            if method.identify(terminal):
                return method
        raise ValueError(f"Unsupported terminal: {terminal}")

    @cached(cache={}, key=lambda self, terminal: terminal)
    def __contains__(self, terminal: Type[Terminal]) -> bool:
        """
        Check if a terminal is in the registry.
        """
        return any(method.identify(terminal) for method in self.methods)

    def generate_casts(
        self,
        value: str | String,
        terminal: Terminal,
        *,
        state: State = State(),
        config: Config = Config(),
        session: Session
    ) -> Generator[Result[U], None, None]:
        """
        Generate casts for a terminal.
        """
        return self.get(terminal).generate_casts(value, terminal, state=state, config=config, session=session)

    def register(self, terminal: Terminal) -> Terminal:
        """
        Register a terminal.
        """
        self.methods.append(terminal)
        # Reset the caches
        # self.get.cache_clear()
        # self.__contains__.cache_clear()
        return terminal


combinators = CombinatorRegistry()
terminals = TerminalRegistry()
