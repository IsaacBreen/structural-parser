from __future__ import annotations

import typing
from typing import Any
from typing import Any
from typing import Any
from typing import ClassVar
from typing import Generator
from typing import Literal

from typing_inspect import is_union_type

from structural_parser.behavior.parse.structures.combinator.choice import ChoiceProxy
from structural_parser.behavior.parse.structures.traits import Combinator
from structural_parser.behavior.parse.structures.traits import CombinatorConvertor
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode


class UnionChoice(CombinatorConvertor):
    __node_behaviour__: ClassVar[Literal["sequence", "choice", "repeat"]] = "choice"

    @staticmethod
    def __target_check__(cls: type) -> bool:
        return is_union_type(cls)

    @staticmethod
    def flatten(self) -> PrimitivizedNode:
        return PrimitivizedNode(children=tuple(typing.get_args(self)))

    @staticmethod
    def convert(node: PrimitivizedNode, id: int) -> Combinator:
        return ChoiceProxy(node.children, id=id)

    @staticmethod
    def unflatten(node: PrimitivizedNode) -> ~Generator[Any, Any, Any]:
        # assert len(node.children) == 1
        return node.children
