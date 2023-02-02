from __future__ import annotations

import logging
import uuid
from typing import Any
from typing import Callable
from typing import ParamSpec
from typing import TypeVar

import tqdm
from attrs import define
from attrs import field
from rich.tree import Tree

from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.funcresult import err
from structural_parser.structures.funcresult import ok
from structural_parser.structures.result import Result
from structural_parser.structures.string import String


T = TypeVar("T")
P = ParamSpec("P")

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
    backtrack_min_log_length: int = field(default=1000)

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

    def register_backtrack(self, value_start: str | String, value_before_fail: str | String) -> None:
        """
        Register a backtrack.
        """
        # Set the progress bar's position
        backtrack_length = len(value_start) - len(value_before_fail)
        if backtrack_length > self.backtrack_min_log_length:
            logging.info(f"Backtracking {backtrack_length} characters")

    def register_call(self, fn: Callable[P, T], *args: P.args, **kwargs: P.kwargs) -> None:
        """
        Register a function call.
        """
        pass