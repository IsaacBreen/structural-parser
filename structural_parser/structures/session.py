from __future__ import annotations

import re
from typing import Any

from attrs import define
from attrs import field

from structural_parser.utils.nothing import Nothing


@define(frozen=False)
class PartialMatchInfo:
    leftover: str
    expected: list[Any]


@define(frozen=False)
class Session:
    longest_partial_match: PartialMatchInfo = field(default=None)

    def register_partial_match(self, leftover: str, expected: Any) -> None:
        if self.longest_partial_match is None or len(leftover) > len(self.longest_partial_match.leftover):
            self.longest_partial_match = PartialMatchInfo(leftover, [expected])
        elif len(leftover) == len(self.longest_partial_match.leftover):
            self.longest_partial_match.expected.append(expected)
