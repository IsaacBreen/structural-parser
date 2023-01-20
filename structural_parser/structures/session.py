from __future__ import annotations

import re
from typing import Any

from attrs import define
from attrs import field

from structural_parser.utils.nothing import Nothing


@define(frozen=False)
class MismatchInfo:
    leftover: str
    expected: list[Any]


@define(frozen=False)
class Session:
    longest_mismatch: MismatchInfo = field(default=None)

    def register_mismatch(self, leftover: str, expected: Any) -> None:
        if self.longest_mismatch is None or len(leftover) > len(self.longest_mismatch.leftover):
            self.longest_mismatch = MismatchInfo(leftover, [expected])
        elif len(leftover) == len(self.longest_mismatch.leftover):
            self.longest_mismatch.expected.append(expected)
