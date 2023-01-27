from typing import Type
from typing import get_args
from typing import overload

from cachetools import cached

from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import combinators
from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import terminals
from structural_parser.behaviors.cast_string_as_dataclass.proxy_nodes.choiceproxy import ChoiceProxy
from structural_parser.behaviors.cast_string_as_dataclass.proxy_nodes.choiceproxy import RepeatProxy
from structural_parser.behaviors.cast_string_as_dataclass.proxy_nodes.literalproxy import RegexProxy
from structural_parser.behaviors.cast_string_as_dataclass.proxy_nodes.sequenceproxy import SequenceProxy
from structural_parser.behaviors.cast_string_as_dataclass.proxy_nodes.literalproxy import LiteralProxy
from structural_parser.behaviors.cast_string_as_dataclass.special_types import RegisteredNode
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal


@overload
def resolve_class(cls: Type[Combinator | Terminal]) -> Type[Combinator | Terminal]:
    ...


@overload
def resolve_class(cls: Type[RegisteredNode]) -> Type[Combinator | Terminal]:
    ...


@cached(cache={})
def resolve_class(cls: Type[RegisteredNode | Combinator | Terminal]) -> Type[Combinator | Terminal]:
    if not isinstance(cls, Combinator | Terminal):
        assert isinstance(cls, RegisteredNode)
        if cls in combinators:
            return combinators.get(cls)
        else:
            return terminals.get(cls)
    else:
        return cls

def proxify(value: Type[Combinator | Terminal | RegisteredNode]) -> tuple[Type[Combinator | Terminal], dict[int, Type[Combinator | Terminal | RegisteredNode]]]:
    """
    Convert nodes into proxy nodes, and return a mapping from the original nodes to their proxy node ids.
    """

    # This is a mapping from the original nodes to their proxy node ids.
    node_mapping: dict[Type[Combinator | Terminal | RegisteredNode], int] = {}
    id_mapping: dict[int, SequenceProxy | ChoiceProxy | LiteralProxy] = {}
    value_mapping: dict[int, Type[Combinator | Terminal | RegisteredNode]] = {}

    id_generator = (i for i in range(0, 1000000))

    proxies = {"sequence": SequenceProxy, "choice": ChoiceProxy, "repeat": RepeatProxy, "literal": LiteralProxy, "regex": RegexProxy}

    def _proxify(value: Type[Combinator | Terminal | RegisteredNode]) -> SequenceProxy | ChoiceProxy | LiteralProxy:
        if value in node_mapping:
            return id_mapping[node_mapping[value]]

        cls = resolve_class(value)

        if issubclass(cls, Combinator):
            # This is a combinator.
            # We need to convert it into a proxy combinator.
            # We also need to proxify its arguments.
            id = next(id_generator)
            proxy = proxies[cls.__node_behaviour__](id=id, args=())
            id_mapping[id] = proxy
            node_mapping[value] = id
            args = tuple(_proxify(arg) for arg in cls.get_args(value))
            proxy.args = args
            value_mapping[id] = value
            return proxy

        elif issubclass(cls, Terminal):
            # This is a terminal.
            # We need to convert it into a proxy terminal.
            id = next(id_generator)
            if cls.__node_behaviour__ == "literal":
                proxy = LiteralProxy(id=id, value_to_match=get_args(value)[0])
            elif cls.__node_behaviour__ == "regex":
                proxy = RegexProxy(id=id, pattern=get_args(value)[0])
            else:
                raise TypeError(f"Invalid type: {cls}")
            node_mapping[value] = id
            id_mapping[id] = proxy
            value_mapping[id] = value
            return proxy

        else:
            raise TypeError(f"Invalid type: {cls}")

    return _proxify(value), value_mapping
