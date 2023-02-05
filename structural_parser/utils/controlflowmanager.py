from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field
from dataclasses import replace
from typing import Optional
from typing import TypeVar

T = TypeVar("T")
V = TypeVar("V")

History = int


@dataclass(frozen=True, slots=True, kw_only=True)
class ControlFlowManager:
    history: History = field(default=0)
    cursor: int = field(default=0)
    current_bits: int = field(default=1)

    def __post_init__(self):
        assert self.cursor >= 0
        assert self.current_bits >= 0
        assert self.current_bits == 1

    def next(self, branches: int) -> ControlFlowManager:
        assert branches == 2
        # branches += 1  # leave room for an invalid backtracking branch
        # bits_required = branches.bit_length()
        bits_required = 1
        return self.replace(
            current_bits=bits_required,
            cursor=self.cursor + bits_required,
        )

    def get(self) -> int:
        value = (self.history >> (self.cursor - self.current_bits)) & ((1 << self.current_bits) - 1)
        return value

    def backtrack_to(self, to: ControlFlowManager) -> ControlFlowManager:
        if to.cursor == self.cursor:
            return self
        # assert to.history & ((1 << (to.cursor - to.current_bits)) - 1) == self.history & ((1 << (to.cursor - to.current_bits)) - 1)
        return self.replace(cursor=to.cursor, current_bits=to.current_bits)

    def backtracking(self) -> bool:
        return (self.history >> self.cursor) != 0

    def try_another(self) -> Optional[ControlFlowManager]:
        """
        Increment the left-most non-zero bit in the history and discard everything after it.
        """
        cursor = self.cursor - 1
        while (self.history >> cursor) & 1 != 0:
            cursor -= 1
        return self.replace(history=(self.history + (1 << cursor)) & ((1 << (cursor + 1)) - 1), cursor=cursor + 1)

    def can_try_another_subsequent_to(self, pos: int) -> bool:
        """
        Returns true if there is an unset bit between the given position and the cursor.
        """
        assert pos <= self.cursor
        return ((self.history >> pos) & ((1 << (self.cursor - pos)) - 1)) != ((1 << (self.cursor - pos)) - 1)

    def replace(
        self,
        history: Optional[History] = None,
        cursor: Optional[int] = None,
        current_bits: Optional[int] = None,
    ) -> ControlFlowManager:
        kwargs = {}
        if history is not None:
            kwargs["history"] = history
        if cursor is not None:
            kwargs["cursor"] = cursor
        if current_bits is not None:
            kwargs["current_bits"] = current_bits
        return replace(
            self,
            **kwargs,
        )
