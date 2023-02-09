from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PostponedInit:
    id: int
    args: tuple
