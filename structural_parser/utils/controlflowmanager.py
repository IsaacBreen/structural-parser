from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field
from dataclasses import replace
from typing import TypeVar

T = TypeVar("T")
V = TypeVar("V")


@dataclass(frozen=True, slots=True, kw_only=True)
class ControlFlowManager:
    # history: ImmutableList[int] = field(default=ImmutableList(()))
    history: int = field(default=0)
    cursor: int = field(default=0)
    current_branches: int = field(default=0)
    current_bits: int = field(default=0)

    def next(self, branches: int) -> ControlFlowManager:
        branches += 1  # leave room for an invalid backtracking branch
        bits_required = branches.bit_length()
        return self.replace(
            current_branches=branches,
            current_bits=bits_required,
            cursor=self.cursor + bits_required,
        )

    def get(self) -> int:
        value = self.history >> (self.cursor - self.current_bits) & ((1 << self.current_bits) - 1)
        assert value < self.current_branches
        return value

    def track_to(self, to: ControlFlowManager) -> ControlFlowManager:
        assert to.cursor <= self.cursor
        return self.replace(cursor=to.cursor, current_branches=to.current_branches, current_bits=to.current_bits)

    def forget_subsequent(self) -> ControlFlowManager:
        return self.replace(history=self.history & ((1 << self.cursor) - 1))

    def can_increment_current(self) -> bool:
        return self.get() + 1 < self.current_branches

    def increment_current(self) -> ControlFlowManager:
        if not self.can_increment_current():
            raise ValueError("Cannot increment current")
        return self.replace(history=self.history + (1 << (self.cursor - self.current_bits)))

    def cursor_at_end(self) -> bool:
        return (self.history >> self.cursor) == 0

    def backtracking(self) -> bool:
        return not self.cursor_at_end()

    def replace(
        self, history: int = None, cursor: int = None, current_branches: int = None, current_bits: int = None
    ) -> ControlFlowManager:
        return replace(
            self,
            history=history if history is not None else self.history,
            cursor=cursor if cursor is not None else self.cursor,
            current_branches=current_branches if current_branches is not None else self.current_branches,
            current_bits=current_bits if current_bits is not None else self.current_bits,
        )
