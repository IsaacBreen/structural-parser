from __future__ import annotations

from typing import Mapping

import cython
from cython.dataclasses import dataclass
from cython.dataclasses import field
from immutabledict import immutabledict

from structural_parser.behavior.parse.core.structures.base_classes import Combinator
from structural_parser.structures.identifier import Identifier


@cython.cclass
@dataclass(frozen=True)
class Config:
    symbol_table: immutabledict[Identifier, Combinator] = field(default_factory=immutabledict)

    def __post_init__(self) -> None:
        if isinstance(self.symbol_table, Mapping) and not isinstance(self.symbol_table, immutabledict):
            object.__setattr__(self, "symbol_table", immutabledict(self.symbol_table))
        assert isinstance(self.symbol_table, immutabledict)
        assert all(isinstance(k, Identifier) for k in self.symbol_table)
        assert all(isinstance(v, Combinator) for v in self.symbol_table.values())
