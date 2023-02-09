from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field
from typing import TYPE_CHECKING

from frozendict import frozendict

from structural_parser.structures.identifier import Identifier

if TYPE_CHECKING:
    from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import Combinator


@dataclass(frozen=True, slots=True)
class Config:
    symbol_table: frozendict[Identifier, Combinator] = field(default_factory=frozendict)

