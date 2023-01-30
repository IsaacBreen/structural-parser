from __future__ import annotations

from typing import Any

from attrs import define
from attrs import field

from structural_parser.structures.string import String
import uuid

@define(frozen=False)
class MismatchInfo:
    leftover: str
    expected: list[Any]


@define(frozen=False)
class Session:
    longest_mismatch: MismatchInfo = field(default=None)
    num_mismatches: int = field(default=0)
    id: int = field(factory=lambda: uuid.uuid4().int)

    def register_mismatch(self, leftover: str | String, expected: Any) -> None:
        self.num_mismatches += 1
        if self.longest_mismatch is None or len(leftover) < len(
                self.longest_mismatch.leftover
        ):
            self.longest_mismatch = MismatchInfo(leftover, [expected])
        elif len(leftover) == len(self.longest_mismatch.leftover):
            self.longest_mismatch.expected.append(expected)
