from __future__ import annotations

from structural_parser.structures.dataclasses import dataclass
from dataclasses import field
from typing import Type

from cachetools import cached

from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import CombinatorConvertor
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import Terminal


@dataclass(frozen=True)
class CombinatorRegistry:
    """
    A registry of combinators.
    """

    implementations: list[Type[CombinatorConvertor]] = field(default_factory=list)

    @cached(cache={}, key=lambda self, value: value)
    def get(self, t: type) -> Type[CombinatorConvertor]:
        """
        Get a combinator from the registry.
        """
        for method in self.implementations:
            if method.__target_check__(t):
                return method
        raise ValueError(f"Unsupported combinator: {t}")

    @cached(cache={}, key=lambda self, combinator: combinator)
    def __contains__(self, combinator: type) -> bool:
        """
        Check if a combinator is in the registry.
        """
        return any(method.__target_check__(combinator) for method in self.implementations)

    def register(self, combinator: Type[CombinatorConvertor]) -> Type[CombinatorConvertor]:
        """
        Register a combinator.
        """
        self.implementations.append(combinator)
        return combinator


@dataclass(frozen=True)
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
            if method.__target_check__(terminal):
                return method
        raise ValueError(f"Unsupported terminal: {terminal}")

    @cached(cache={}, key=lambda self, terminal: terminal)
    def __contains__(self, terminal: Type[Terminal]) -> bool:
        """
        Check if a terminal is in the registry.
        """
        return any(method.__target_check__(terminal) for method in self.methods)

    def register(self, terminal: Type[Terminal]) -> Type[Terminal]:
        """
        Register a terminal.
        """
        self.methods.append(terminal)
        return terminal


combinators: CombinatorRegistry = CombinatorRegistry()
terminals = TerminalRegistry()
