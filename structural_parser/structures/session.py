from __future__ import annotations

import uuid
from typing import Any

import tqdm
from attrs import define
from attrs import field

from structural_parser.structures.result import Result
from structural_parser.structures.string import String


@define(frozen=False)
class MismatchInfo:
    leftover: str
    expected: list[Any]


@define(frozen=False)
class Session:
    string: String
    longest_mismatch: MismatchInfo = field(default=None)
    num_mismatches: int = field(default=0)
    id: int = field(factory=lambda: uuid.uuid4().int)
    progress_bar: tqdm.tqdm = field(init=False)

    def __attrs_post_init__(self) -> None:
        # Pad chars/second with spaces
        self.progress_bar = tqdm.tqdm(
            total=len(self.string), mininterval=1 / 144, unit="char", unit_scale=True, miniters=-1e10, smoothing=0
        )

    def register_mismatch(self, leftover: str | String, expected: Any) -> None:
        self.num_mismatches += 1
        if self.longest_mismatch is None or len(leftover) < len(self.longest_mismatch.leftover):
            self.longest_mismatch = MismatchInfo(leftover, [expected])
        elif len(leftover) == len(self.longest_mismatch.leftover):
            self.longest_mismatch.expected.append(expected)

    def register_match(self, value: str | String, result: Result) -> None:
        """
        Register a match.
        """
        # Set the progress bar's position
        self.progress_bar.n = len(self.string) - len(result.leftover)
        self.progress_bar.update(0)
