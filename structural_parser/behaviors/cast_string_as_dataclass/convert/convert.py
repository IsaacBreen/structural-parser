from dataclasses import is_dataclass
from dataclasses import replace
from typing import Type
from typing import TypeVar

from structural_parser.behaviors.cast_string_as_dataclass.convert.registry import convertor_registry
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.combinator.choice import ChoiceProxy
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.combinator.repeat import RepeatProxy
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.combinator.sequence import SequenceProxy
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.postponed_init import PostponedInit
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.terminal.literal import LiteralProxy
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.terminal.none import NoneProxy
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.terminal.regex import RegexProxy
from structural_parser.behaviors.cast_string_as_dataclass.resolve import resolve_class
from structural_parser.behaviors.cast_string_as_dataclass.special_types import RegisteredNode
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import CombinatorConvertor
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.behaviors.cast_string_as_dataclass.traits import TerminalConvertor
from structural_parser.utils.tree_util.registry import PrimitivizedNode

T = TypeVar("T")
InternalResultNode = TypeVar("InternalResultNode")
LeafResultNode = TypeVar("LeafResultNode")

ResultNode = InternalResultNode | LeafResultNode


def primitivize_tree(
    value: Type[Combinator | Terminal | RegisteredNode],
) -> tuple[Type[Combinator | Terminal], dict[int, Type[Combinator | Terminal | RegisteredNode]]]:
    """
    Convert a compatible object into a tree of primitive types that are easier for the parser to digest.
    """

    # This is a mapping from the original nodes to their proxy node ids.
    node_mapping: dict[Type[Combinator | Terminal | RegisteredNode], int] = {}
    id_mapping: dict[int, Combinator | Terminal] = {}
    value_mapping: dict[int, Type[Combinator | Terminal | RegisteredNode]] = {}

    id_generator = (i for i in range(0, 1000000))

    proxies = {
        "sequence": SequenceProxy,
        "choice"  : ChoiceProxy,
        "repeat"  : RepeatProxy,
        "literal" : LiteralProxy,
        "regex"   : RegexProxy,
        "none"    : NoneProxy,
    }

    def _primitivize_tree(
        value: Type[Combinator | Terminal | RegisteredNode],
    ) -> Combinator | Terminal:
        if value in node_mapping:
            return id_mapping[node_mapping[value]]

        convertor: CombinatorConvertor | TerminalConvertor = convertor_registry[value]
        node_flat: PrimitivizedNode = convertor.flatten(value)
        id = next(id_generator)
        proxy: Combinator | Terminal = convertor.convert(node_flat)
        proxy = replace(proxy, id=id)

        id_mapping[id] = proxy
        node_mapping[value] = id
        converted_children = tuple(_primitivize_tree(child) for child in node_flat.children)
        object.__setattr__(proxy, "args", converted_children)

        assert is_dataclass(proxy)
        value_mapping[id] = value
        return proxy

    return _primitivize_tree(value), value_mapping


def unprimitivize_tree(tree: ResultNode, mapping: dict[int, Type[T]]) -> T:
    """
    Convert a tree of primitive types back into a compatible object.
    """

    if isinstance(tree, PostponedInit):
        cls = mapping[tree.id]
        convertor: CombinatorConvertor | TerminalConvertor = convertor_registry[cls]
        if isinstance(tree.args, tuple | list):
            children = tuple(unprimitivize_tree(child, mapping) for child in tree.args)
        else:
            children = unprimitivize_tree(tree.args, mapping)
        prim: PrimitivizedNode = convertor.flatten(cls)
        unprimitivized = convertor.unflatten(PrimitivizedNode(children=children, aux_data=prim.aux_data))
        return unprimitivized
    else:
        return tree
