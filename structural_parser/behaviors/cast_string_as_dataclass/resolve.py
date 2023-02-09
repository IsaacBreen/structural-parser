from __future__ import annotations

from typing import Type
from typing import Union
from typing import overload

from cachetools import cached

from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import combinators
from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import terminals
from structural_parser.behaviors.cast_string_as_dataclass.special_types import RegisteredNode
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import CombinatorConvertor
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import Terminal
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import TerminalConvertor


@overload
def resolve_class(cls: Type[Combinator | Terminal]) -> Type[Combinator | Terminal]:
    ...


@overload
def resolve_class(cls: Type[RegisteredNode]) -> Type[Combinator | Terminal]:
    ...


@cached(cache={})
def resolve_class(cls: Type[RegisteredNode | Combinator | Terminal]) -> Combinator | Terminal |  Type[Combinator | Terminal | CombinatorConvertor | TerminalConvertor]:
    if not isinstance(cls, (Combinator, Terminal)):
        assert isinstance(cls, RegisteredNode)
        if cls in combinators:
            return combinators.get(cls)
        elif cls in terminals:
            return terminals.get(cls)
        else:
            raise ValueError(f"Could not resolve {cls}")
    else:
        return cls
