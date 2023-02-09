from __future__ import annotations
from __future__ import annotations

import typing
from typing import Any
from typing import Any
from typing import Any
from typing import Any
from typing import Any
from typing import Any
from typing import ClassVar
from typing import Generator
from typing import Generator
from typing import Literal
from typing import Literal

from typing_inspect import is_literal_type
from typing_inspect import is_literal_type

from structural_parser.behavior.parse.structures.combinator.choice import ChoiceProxy
from structural_parser.behavior.parse.structures.terminal.literal import LiteralProxy
from structural_parser.behavior.parse.structures.traits import Combinator
from structural_parser.behavior.parse.structures.traits import CombinatorConvertor
from structural_parser.behavior.parse.structures.traits import Terminal
from structural_parser.behavior.parse.structures.traits import TerminalConvertor
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode


class LiteralLiteral(TerminalConvertor):
    __node_behaviour__: ClassVar[Literal["literal", "regex"]] = "literal"

    @staticmethod
    def __target_check__(cls: type) -> bool:
        return is_literal_type(cls) and len(typing.get_args(cls)) == 1

    @staticmethod
    def flatten(self) -> PrimitivizedNode:
        return PrimitivizedNode(children=(), aux_data=typing.get_args(self)[0])

    @staticmethod
    def convert(node: PrimitivizedNode, id: int) -> Terminal:
        return LiteralProxy(node.aux_data, id=id)

    @staticmethod
    def unflatten(node: PrimitivizedNode) -> ~Generator[Any, Any, Any]:
        return str(node.children)


class LiteralChoice(CombinatorConvertor):
    @staticmethod
    def __target_check__(cls: type) -> bool:
        return is_literal_type(cls) and len(typing.get_args(cls)) > 1

    @staticmethod
    def flatten(self) -> PrimitivizedNode:
        return PrimitivizedNode(children=tuple(Literal[value] for value in typing.get_args(self)))

    @staticmethod
    def convert(node: PrimitivizedNode, id: int) -> Combinator:
        return ChoiceProxy(node.children, id=id)

    @staticmethod
    def unflatten(node: PrimitivizedNode) -> ~Generator[Any, Any, Any]:
        assert len(node.children) == 1
        return node.children[0]
