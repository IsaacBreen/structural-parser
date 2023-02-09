from __future__ import annotations

from structural_parser.structures.dataclasses import dataclass
from dataclasses import field
from typing import TYPE_CHECKING

from immutabledict import immutabledict

from structural_parser.structures.identifier import Identifier

if TYPE_CHECKING:
    from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import Combinator


@dataclass(frozen=True)
class Config:
    symbol_table: immutabledict[Identifier, Combinator] = field(default_factory=immutabledict)

