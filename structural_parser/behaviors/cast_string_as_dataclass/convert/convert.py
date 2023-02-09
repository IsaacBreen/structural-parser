from __future__ import annotations
from dataclasses import is_dataclass
from dataclasses import replace
from typing import Optional
from typing import Type
from typing import TypeVar
from typing import Union

from structural_parser.behaviors.cast_string_as_dataclass.convert.registry import convertor_registry
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.combinator.alias import Alias
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.postponed_init import PostponedInit
from structural_parser.behaviors.cast_string_as_dataclass.special_types import RegisteredNode
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import CombinatorConvertor
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import Terminal
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import TerminalConvertor
from structural_parser.structures.identifier import Identifier
from structural_parser.utils.tree_util.registry import PrimitivizedNode

T = TypeVar("T")
InternalResultNode = TypeVar("InternalResultNode")
LeafResultNode = TypeVar("LeafResultNode")

ResultNode = Union[InternalResultNode, LeafResultNode]


def primitivize_tree(
    value: Type[Combinator | Terminal | RegisteredNode], alias_everything: bool = False
) -> tuple[
    Combinator | Terminal,
    dict[int, Type[Combinator | Terminal | RegisteredNode]],
    dict[Identifier, Combinator | Terminal],
    dict[Identifier, Combinator | Terminal],
]:
    """
    Convert a compatible object into a tree of primitive types that are easier for the parser to digest.
    """

    # This is a mapping from the original nodes to their proxy node ids.
    node_mapping: dict[Type[Combinator | Terminal | RegisteredNode], Identifier] = {}
    id_mapping: dict[Identifier, Optional[Combinator | Terminal]] = {}
    value_mapping: dict[Identifier, Type[Combinator | Terminal | RegisteredNode]] = {}
    aliased: set[Identifier] = set()

    def make_id_generator():
        identifier = 0
        while True:
            yield identifier
            identifier += 1

    id_generator = make_id_generator()

    def _primitivize_tree(
        value: Type[Combinator | Terminal | RegisteredNode],
    ) -> Combinator | Terminal:
        if value in node_mapping:
            identifier = node_mapping[value]
            if id_mapping[identifier] is None:
                aliased.add(identifier)
                return Alias(identifier)
            else:
                return id_mapping[identifier]

        identifier = next(id_generator)
        node_mapping[value] = identifier
        value_mapping[identifier] = value
        id_mapping[identifier] = None

        convertor: CombinatorConvertor | TerminalConvertor = convertor_registry[value]
        node_flat: PrimitivizedNode = convertor.flatten(value)

        converted_children = tuple(_primitivize_tree(child) for child in node_flat.children)

        proxy: Combinator | Terminal = convertor.convert(node_flat._replace(children=converted_children), id=identifier)
        assert is_dataclass(proxy)
        proxy = replace(proxy, id=identifier)

        id_mapping[identifier] = proxy
        if alias_everything:
            aliased.add(identifier)
            return Alias(identifier)
        else:
            return proxy

    proxy = _primitivize_tree(value)

    alias_mapping: dict[Identifier, Combinator | Terminal] = {
        identifier: id_mapping[identifier] for identifier in aliased
    }

    assert all(isinstance(node, (Combinator, Terminal)) for node in id_mapping.values())
    id_mapping: dict[Identifier, Combinator | Terminal] = id_mapping

    return proxy, value_mapping, alias_mapping, id_mapping


def unprimitivize_tree(tree: ResultNode, mapping: dict[int, Type[T]]) -> T:
    """
    Convert a tree of primitive types back into a compatible object.
    """

    if isinstance(tree, PostponedInit):
        cls = mapping[tree.id]
        convertor: CombinatorConvertor | TerminalConvertor = convertor_registry[cls]
        if isinstance(tree.args, (tuple, list)):
            children = tuple(unprimitivize_tree(child, mapping) for child in tree.args)
        else:
            children = unprimitivize_tree(tree.args, mapping)
        prim: PrimitivizedNode = convertor.flatten(cls)
        unprimitivized = convertor.unflatten(PrimitivizedNode(children=children, aux_data=prim.aux_data))
        return unprimitivized
    else:
        return tree
