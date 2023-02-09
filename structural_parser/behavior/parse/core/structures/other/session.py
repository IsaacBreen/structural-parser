from __future__ import annotations

import logging
import uuid
from typing import Any
from typing import Callable
from typing import TypeVar

import tqdm
from typing_extensions import ParamSpec

from structural_parser.behavior.parse.core.structures.other.result import Result
from structural_parser.behavior.parse.core.structures.other.statefulstring import StatefulString

T = TypeVar("T")
P = ParamSpec("P")

import cython
from cython.dataclasses import dataclass, field


@cython.cclass
@dataclass(frozen=True)
class MismatchInfo:
    leftover: str
    expected: list[Any]


@cython.cclass
@dataclass(frozen=False)
class Session:
    string: StatefulString
    longest_mismatch: MismatchInfo = field(default=None)
    num_mismatches: int = field(default=0)
    id: int = field(default_factory=lambda: uuid.uuid4().int)
    progress_bar: tqdm.tqdm = field(init=False)
    backtrack_min_log_length: int = field(default=1000)
    verbose: bool = field(default=True)

    def __post_init__(self) -> None:
        # Pad chars/second with spaces
        if self.verbose:
            self.progress_bar = tqdm.tqdm(
                total=len(self.string), mininterval=1 / 144, unit="char", unit_scale=True, miniters=-1e10, smoothing=0
            )

    def register_mismatch(self, leftover: str | StatefulString, expected: Any) -> None:
        """
        Register a mismatch.
        """
        if self.verbose:
            self.num_mismatches += 1
            if self.longest_mismatch is None or len(leftover) < len(self.longest_mismatch.leftover):
                self.longest_mismatch = MismatchInfo(leftover, [expected])
            elif len(leftover) == len(self.longest_mismatch.leftover):
                self.longest_mismatch.expected.append(expected)

    def register_match(self, value: str | StatefulString, result: Result) -> None:
        """
        Register a match.
        """
        if self.verbose:
            # Set the progress bar's position
            self.progress_bar.n = len(self.string) - len(result.leftover)
            self.progress_bar.update(0)

    def register_backtrack(self, value_start: str | StatefulString, value_before_fail: str | StatefulString) -> None:
        """
        Register a backtrack.
        """
        if self.verbose:
            # Set the progress bar's position
            backtrack_length = len(value_start) - len(value_before_fail)
            if backtrack_length > self.backtrack_min_log_length:
                logging.info(f"Backtracking {backtrack_length} characters")

    def register_call(self, fn: Callable[P, T], *args: P.args, **kwargs: P.kwargs) -> None:
        """
        Register a function call.
        """
        pass
