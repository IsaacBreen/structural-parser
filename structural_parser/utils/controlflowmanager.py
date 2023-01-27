from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field
from dataclasses import replace
from typing import TypeVar

from structural_parser.utils.debug.profile.hit import hits

T = TypeVar("T")
V = TypeVar("V")


@dataclass(frozen=True)
class ControlFlowManager:
    history: tuple[int, ...] = field(default=())
    cursor: int = field(default=-1)

    def get(self) -> int:
        if not 0 <= self.cursor < len(self.history):
            raise ValueError("Cursor out of bounds")
        return self.history[self.cursor]

    def add(self) -> ControlFlowManager:
        if self.backtracking():
            raise ValueError("Cannot add when backtracking")
        hits["Append to history"] += 1
        hits["Append to history items total"] += len(self.history) + 1
        return self.replace(history=(*self.history, 0))

    def next(self, branches: int) -> ControlFlowManager:
        if self.backtracking():
            return self.advance()
        else:
            return self.add().advance()

    def advance(self) -> ControlFlowManager:
        if self.cursor == len(self.history) - 1:
            raise ValueError("Cannot advance when cursor is at the end of the history")
        return self.replace(cursor=self.cursor + 1)

    def backtrack(self) -> ControlFlowManager:
        if self.cursor == 0:
            raise ValueError("Cannot backtrack when cursor is at the beginning of the history")
        return self.replace(cursor=self.cursor - 1)

    def fully_backtrack(self) -> ControlFlowManager:
        if len(self.history) == 0:
            return self.replace(history=(), cursor=-1)
        return self.replace(cursor=0)

    def track_to(self, index: int) -> ControlFlowManager:
        if not -1 <= index < len(self.history):
            raise ValueError("Cannot track to an index that is not in the history")
        return self.replace(cursor=index)

    def forget_subsequent(self) -> ControlFlowManager:
        return self.replace(history=self.history[: self.cursor + 1])

    def increment_current(self) -> ControlFlowManager:
        if not self.cursor == len(self.history) - 1:
            raise ValueError("Cannot increment_current when cursor is at the end of the history")
        hits["Append to history"] += 1
        hits["Append to history items total"] += len(self.history) + 1
        return self.replace(history=(*self.history[:-1], self.history[-1] + 1))

    def increment_last(self) -> ControlFlowManager:
        hits["Append to history"] += 1
        hits["Append to history items total"] += len(self.history) + 1
        return self.replace(history=(*self.history[:-1], self.history[-1] + 1))

    def backtracking(self) -> bool:
        return not self.cursor == len(self.history) - 1

    def cursor_at_end(self) -> bool:
        return self.cursor == len(self.history) - 1

    def replace(self, history: tuple[int, ...] = None, cursor: int = None) -> ControlFlowManager:
        hits["ControlFlowManager.replace"] += 1
        return replace(
            self,
            history=history if history is not None else self.history,
            cursor=cursor if cursor is not None else self.cursor,
        )
