from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field
from typing import Mapping
from typing import TYPE_CHECKING

from immutabledict import immutabledict

from structural_parser.structures.identifier import Identifier

from structural_parser.behavior.parse.core.structures.base_classes import Combinator


@dataclass(frozen=True)
class Config:
    symbol_table: immutabledict[Identifier, Combinator] = field(default_factory=immutabledict)

    def __post_init__(self) -> None:
        if isinstance(self.symbol_table, Mapping) and not isinstance(self.symbol_table, immutabledict):
            object.__setattr__(self, "symbol_table", immutabledict(self.symbol_table))
        assert isinstance(self.symbol_table, immutabledict)
        assert all(isinstance(k, Identifier) for k in self.symbol_table)
        assert all(isinstance(v, Combinator) for v in self.symbol_table.values())