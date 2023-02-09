from __future__ import annotations

import re
import typing
from dataclasses import is_dataclass
from types import NoneType
from typing import Any
from typing import ClassVar
from typing import Generator
from typing import List
from typing import Literal
from typing import get_origin

from cachetools import cached
from typing_inspect import is_generic_type
from typing_inspect import is_literal_type
from typing_inspect import is_tuple_type
from typing_inspect import is_union_type

from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.combinator.choice import ChoiceProxy
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.combinator.repeat import RepeatProxy
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.combinator.sequence import SequenceProxy
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.terminal.literal import LiteralProxy
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.terminal.none import NoneProxy
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.terminal.regex import RegexProxy
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import CombinatorConvertor
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import Terminal
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import TerminalConvertor
from structural_parser.structures.dataclasses import METADATA_KEY
from structural_parser.structures.dataclasses import get_matcher
from structural_parser.utils.resolve_types import fields
from structural_parser.utils.tree_util.registry import PrimitivizedNode


class DataclassSequence(CombinatorConvertor):
    __node_behaviour__: ClassVar[Literal["sequence", "choice", "repeat"]] = "sequence"

    @staticmethod
    def __target_check__(cls: type) -> bool:
        """
        Check if the class is a dataclass.

        Args:
            cls: The class to check.

        Returns:
            True if the class is a dataclass.
        """
        return is_dataclass(cls) or is_generic_type(cls) and is_dataclass(get_origin(cls))

    @staticmethod
    def flatten(self) -> PrimitivizedNode:
        """
        Expose the dataclass fields as children of the node.

        Args:
            self: The node to primitivize

        Returns:
            The exposed children.
        """
        return PrimitivizedNode(children=tuple(get_matcher(field) for field in fields(self)), aux_data=self)

    @staticmethod
    @cached(cache={})
    def convert(node: PrimitivizedNode, id: int) -> Combinator:
        """
        Convert the dataclass fields into a combinator.

        Args:
            node: The node to convert.

        Returns:
            The combinator.
        """
        return SequenceProxy(node.children, id=id)

    @staticmethod
    def unflatten(node: PrimitivizedNode) -> ~Generator[Any, Any, Any]:
        """
        Initialize the dataclass.

        Args:
            children: The dataclass fields.
            aux_data: The dataclass.

        Returns:
            The initialized dataclass.
        """
        cls = node.aux_data
        children = node.children
        # Zip the arguments with the dataclass field names
        kwargs = {}
        for field, argument in zip(fields(cls), children):
            # Apply a converter if one is defined
            if converter := field.metadata.get(METADATA_KEY, {}).get("converter"):
                argument = converter(argument)
            kwargs[field.name] = argument
        value = cls(**kwargs)
        # If the dataclass has a validator defined, ensure it passes
        if hasattr(value, "__validator__") and not value.__validator__():
            return
        # Return the dataclass
        return value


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


class NoneTypeCombinator(TerminalConvertor):
    __node_behaviour__: ClassVar[Literal["literal", "regex", "none"]] = "none"

    @staticmethod
    def __target_check__(cls: type) -> bool:
        return cls is NoneType

    @staticmethod
    def flatten(self) -> PrimitivizedNode:
        return PrimitivizedNode(children=())

    @staticmethod
    def convert(node: PrimitivizedNode, id: int) -> Terminal:
        return NoneProxy(id=id)

    @staticmethod
    def unflatten(node: PrimitivizedNode) -> ~Generator[Any, Any, Any]:
        return None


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
        return str(node.children)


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
