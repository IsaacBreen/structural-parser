from __future__ import annotations

from structural_parser.structures.dataclasses import dataclass


@dataclass(frozen=True, slots=True, kw_only=True)
class PostponedInit:
    id: int
    args: tuple
