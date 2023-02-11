from __future__ import annotations
from __future__ import annotations

from abc import ABCMeta
from abc import ABCMeta
from abc import abstractmethod
from abc import abstractmethod
from abc import abstractmethod
from abc import abstractmethod
from typing import Any
from typing import Any
from typing import Any
from typing import Generator

from structural_parser.behavior.parse.core.structures.base_classes import Combinator
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode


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


class TerminalConvertor(CombinatorConvertor, metaclass=ABCMeta):
    ...
