from __future__ import annotations

import re
from typing import Any
from typing import ClassVar
from typing import Generator
from typing import Literal

from structural_parser.behavior.parse.core.structures.base_classes import Terminal
from structural_parser.behavior.convert.convertor import TerminalConvertor
from structural_parser.behavior.parse.core.structures.terminal.regex import RegexProxy
from structural_parser.utils.tree_util.registry import PrimitivizedNode


class RegexLiteral(TerminalConvertor):
    __node_behaviour__: ClassVar[Literal["literal", "regex"]] = "regex"

    @staticmethod
    def __target_check__(cls: type) -> bool:
        return isinstance(cls, re.Pattern)

    @staticmethod
    def flatten(self) -> PrimitivizedNode:
        return PrimitivizedNode(children=(), aux_data=self)

    @staticmethod
    def convert(node: PrimitivizedNode, id: int) -> Terminal:
        return RegexProxy(node.aux_data, id=id)

    @staticmethod
    def unflatten(node: PrimitivizedNode) -> ~Generator[Any, Any, Any]:
        assert isinstance(node.children, tuple)
        assert len(node.children) == 1
        return str(node.children[0])
