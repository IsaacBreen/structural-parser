from __future__ import annotations

import typing
from typing import Any
from typing import Any
from typing import Any
from typing import ClassVar
from typing import Generator
from typing import List
from typing import Literal
from typing import get_origin

from structural_parser.behavior.parse.structures.combinator.repeat import RepeatProxy
from structural_parser.behavior.parse.structures.traits import Combinator
from structural_parser.behavior.parse.structures.traits import CombinatorConvertor
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode


class ListRepeat(CombinatorConvertor):
    __node_behaviour__: ClassVar[Literal["sequence", "choice", "repeat"]] = "repeat"

    @staticmethod
    def __target_check__(cls: type) -> bool:
        return get_origin(cls) in (list, List)

    @staticmethod
    def flatten(self) -> PrimitivizedNode:
        return PrimitivizedNode(children=tuple(typing.get_args(self)))

    @staticmethod
    def convert(node: PrimitivizedNode, id: int) -> Combinator:
        return RepeatProxy(node.children, id=id)

    @staticmethod
    def unflatten(node: PrimitivizedNode) -> ~Generator[Any, Any, Any]:
        return list(node.children)
