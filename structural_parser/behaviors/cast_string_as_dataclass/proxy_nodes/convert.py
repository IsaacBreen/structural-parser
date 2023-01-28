from typing import Type
from typing import TypeVar
from typing import get_args

from structural_parser.behaviors.cast_string_as_dataclass.proxy_nodes.choiceproxy import ChoiceProxy
from structural_parser.behaviors.cast_string_as_dataclass.proxy_nodes.literalproxy import LiteralProxy
from structural_parser.behaviors.cast_string_as_dataclass.proxy_nodes.none import NoneProxy
from structural_parser.behaviors.cast_string_as_dataclass.proxy_nodes.postponed_init import PostponedInit
from structural_parser.behaviors.cast_string_as_dataclass.proxy_nodes.regex import RegexProxy
from structural_parser.behaviors.cast_string_as_dataclass.proxy_nodes.repeat import RepeatProxy
from structural_parser.behaviors.cast_string_as_dataclass.proxy_nodes.sequenceproxy import SequenceProxy
from structural_parser.behaviors.cast_string_as_dataclass.resolve import resolve_class
from structural_parser.behaviors.cast_string_as_dataclass.special_types import RegisteredNode
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal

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
    id_mapping: dict[int, SequenceProxy | ChoiceProxy | LiteralProxy] = {}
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
    ) -> SequenceProxy | ChoiceProxy | LiteralProxy:
        if value in node_mapping:
            return id_mapping[node_mapping[value]]

        cls = resolve_class(value)

        if issubclass(cls, Combinator):
            # This is a combinator.
            # We need to convert it into a proxy combinator.
            # We also need to primitivize_tree its arguments.
            id = next(id_generator)
            proxy = proxies[cls.__node_behaviour__](id=id, args=())
            id_mapping[id] = proxy
            node_mapping[value] = id
            args = tuple(_primitivize_tree(arg) for arg in cls.get_args(value))
            object.__setattr__(proxy, "args", args)
            value_mapping[id] = value
            return proxy

        elif issubclass(cls, Terminal):
            # This is a terminal.
            # We need to convert it into a proxy terminal.
            id = next(id_generator)
            if cls.__node_behaviour__ == "literal":
                proxy = LiteralProxy(id=id, value_to_match=get_args(value)[0])
            elif cls.__node_behaviour__ == "regex":
                proxy = RegexProxy(id=id, pattern=value.pattern)
            elif cls.__node_behaviour__ == "none":
                proxy = NoneProxy()
            else:
                raise TypeError(f"Invalid type: {cls}")
            node_mapping[value] = id
            id_mapping[id] = proxy
            value_mapping[id] = value
            return proxy

        else:
            raise TypeError(f"Invalid type: {cls}")

    return _primitivize_tree(value), value_mapping


def unprimitivize_tree(tree: ResultNode, mapping: dict[int, Type[T]]) -> T:
    """
    Convert a tree of primitive types back into a compatible object.
    """

    if isinstance(tree, PostponedInit):
        cls = mapping[tree.id]
        resolved_cls = resolve_class(cls)
        if isinstance(tree.args, tuple | list):
            children = tuple(unprimitivize_tree(child, mapping) for child in tree.args)
        else:
            children = unprimitivize_tree(tree.args, mapping)
        return resolved_cls.init(cls, children)
    else:
        return tree
