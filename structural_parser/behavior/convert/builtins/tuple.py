from __future__ import annotations
from __future__ import annotations

import typing
from typing import Any
from typing import Any
from typing import Any
from typing import Any
from typing import Any
from typing import Any
from typing import Any
from typing import ClassVar
from typing import ClassVar
from typing import Generator
from typing import Generator
from typing import Literal
from typing import Literal

from typing_inspect import is_tuple_type
from typing_inspect import is_tuple_type

from structural_parser.behavior.parse.structures.combinator.repeat import RepeatProxy
from structural_parser.behavior.parse.structures.combinator.sequence import SequenceProxy
from structural_parser.behavior.parse.structures.traits import Combinator
from structural_parser.behavior.parse.structures.traits import Combinator
from structural_parser.behavior.parse.structures.traits import CombinatorConvertor
from structural_parser.behavior.parse.structures.traits import CombinatorConvertor
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode


class TupleSequence(CombinatorConvertor):
    __node_behaviour__: ClassVar[Literal["sequence", "choice", "repeat"]] = "sequence"

    @staticmethod
    def __target_check__(cls: Any) -> bool:
        return is_tuple_type(cls) and Ellipsis not in typing.get_args(cls)

    @staticmethod
    def flatten(self) -> PrimitivizedNode:
        return PrimitivizedNode(children=tuple(typing.get_args(self)))

    @staticmethod
    def convert(node: PrimitivizedNode, id: int) -> Combinator:
        return SequenceProxy(node.children, id=id)

    @staticmethod
    def unflatten(node: PrimitivizedNode) -> ~Generator[Any, Any, Any]:
        return tuple(node.children)


class TupleRepeat(CombinatorConvertor):
    __node_behaviour__: ClassVar[Literal["sequence", "choice", "repeat"]] = "repeat"

    @staticmethod
    def __target_check__(cls: type) -> bool:
        return is_tuple_type(cls) and Ellipsis in typing.get_args(cls)

    @staticmethod
    def flatten(self) -> PrimitivizedNode:
        assert Ellipsis in typing.get_args(self)
        assert len(typing.get_args(self)) == 2
        return PrimitivizedNode(children=(typing.get_args(self)[0],))

    @staticmethod
    def convert(node: PrimitivizedNode, id: int) -> Combinator:
        return RepeatProxy(node.children, id=id)

    @staticmethod
    def unflatten(node: PrimitivizedNode) -> ~Generator[Any, Any, Any]:
        return tuple(node.children)
