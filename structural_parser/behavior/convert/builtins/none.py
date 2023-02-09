from __future__ import annotations

from typing import Any
from typing import Any
from typing import Any
from typing import ClassVar
from typing import Generator
from typing import Literal

from structural_parser.behavior.parse.structures.terminal.none import NoneProxy
from structural_parser.behavior.parse.structures.traits import Terminal
from structural_parser.behavior.parse.structures.traits import TerminalConvertor
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode


class NoneTypeCombinator(TerminalConvertor):
    __node_behaviour__: ClassVar[Literal["literal", "regex", "none"]] = "none"

    @staticmethod
    def __target_check__(cls: type) -> bool:
        return cls is type(None)

    @staticmethod
    def flatten(self) -> PrimitivizedNode:
        return PrimitivizedNode(children=())

    @staticmethod
    def convert(node: PrimitivizedNode, id: int) -> Terminal:
        return NoneProxy(id=id)

    @staticmethod
    def unflatten(node: PrimitivizedNode) -> ~Generator[Any, Any, Any]:
        return None
