from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=False)
class PostponedInit:
    id: int
    args: tuple

    def __post_init__(self):
        assert isinstance(self.id, int)
