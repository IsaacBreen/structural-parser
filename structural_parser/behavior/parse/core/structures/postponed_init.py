from __future__ import annotations

import cython
from cython.dataclasses import dataclass


@cython.cclass
@dataclass(frozen=True)
class PostponedInit:
    id: int
    args: tuple
