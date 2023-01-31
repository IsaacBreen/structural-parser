from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field
from dataclasses import replace
from typing import ClassVar
from typing import Optional
from typing import TypeVar

T = TypeVar("T")
V = TypeVar("V")


@dataclass(frozen=True, slots=True, kw_only=True)
class ControlFlowManager:
    history: int = field(default=0)
    cursor: int = field(default=0)
    current_branches: int = field(default=0)
    current_bits: int = field(default=0)
    MAX_HISTORY_SIZE_SO_FAR: ClassVar[int] = 1024

    def next(self, branches: int) -> ControlFlowManager:
        branches += 1  # leave room for an invalid backtracking branch
        bits_required = branches.bit_length()
        return self.replace(
            current_branches=branches,
            current_bits=bits_required,
            cursor=self.cursor + bits_required,
        )

    def get(self) -> int:
        value = (self.history >> (self.cursor - self.current_bits)) & ((1 << self.current_bits) - 1)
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
        if self.history.__sizeof__() > type(self).MAX_HISTORY_SIZE_SO_FAR:
            print(f"Warning: history is getting large: {self.history.__sizeof__()} bytes")
            type(self).MAX_HISTORY_SIZE_SO_FAR = self.history.__sizeof__() * 2

        return self.replace(history=self.history + (1 << (self.cursor - self.current_bits)))

    def cursor_at_end(self) -> bool:
        return (self.history >> self.cursor) == 0

    def backtracking(self) -> bool:
        return not self.cursor_at_end()

    def consistent(self, other_before: ControlFlowManager, other_after: ControlFlowManager) -> bool:
        """
        Compares the corresponding parts of two control flow histories to see if they are consistent.
        """

        # Discard the past
        self_history = self.history >> self.cursor
        other_before_history = other_before.history >> other_before.cursor
        other_after_history = other_after.history >> other_after.cursor

        # Compare the first parts of the self and other before histories
        max_cursor = max(self.cursor, other_before.cursor)

        # Compute the displacement of the other cursor
        displacement = other_after.cursor - other_before.cursor

        # Discard the future
        self_history = self_history & ((1 << displacement) - 1)
        other_before_history = other_before_history & ((1 << displacement) - 1)
        other_after_history = other_after_history & ((1 << displacement) - 1)

        # The histories are consistent iff this part of the self history is the same as the other before history
        return self_history == other_before_history

    def splice(self, other_before: ControlFlowManager, other_after: ControlFlowManager) -> ControlFlowManager:
        """
        Splices the corresponding parts of two control flow histories to see if they are consistent.
        """
        if not self.consistent(other_before, other_after):
            raise ValueError("Cannot splice inconsistent histories")
        # Discard the past
        self_history = self.history >> self.cursor
        other_before_history = other_before.history >> other_before.cursor
        other_after_history = other_after.history >> other_before.cursor

        # Compute the displacement of the other cursor
        displacement = other_after.cursor - other_before.cursor

        # Discard the future
        self_history = self_history & ((1 << displacement) - 1)
        other_before_history = other_before_history & ((1 << displacement) - 1)
        other_after_history = other_after_history & ((1 << displacement) - 1)
        assert other_before_history <= other_after_history

        # The histories are consistent iff this part of the self history is the same as the other before history
        # TODO: this could definitely be done more efficiently
        mask = (1 << displacement) - 1
        self_history_masked = self.history - (self.history & (mask << self.cursor))

        if other_before_history != other_after_history:
            # There was a backtracking branch at some point. Hence, the subsequent history of the other was erased, and
            # so we must erase the subsequent history of self as well.
            self_history_masked = self_history_masked & ((1 << self.cursor) - 1)

        spliced_history = self_history_masked | (other_after_history << self.cursor)

        return self.replace(
            history=spliced_history,
            cursor=self.cursor + displacement,
            current_branches=other_after.current_branches,
            current_bits=other_after.current_bits,
        )

    def replace(
        self,
        history: Optional[int] = None,
        cursor: Optional[int] = None,
        current_branches: Optional[int] = None,
        current_bits: Optional[int] = None,
    ) -> ControlFlowManager:
        kwargs = {}
        if history is not None:
            kwargs["history"] = history
        if cursor is not None:
            kwargs["cursor"] = cursor
        if current_branches is not None:
            kwargs["current_branches"] = current_branches
        if current_bits is not None:
            kwargs["current_bits"] = current_bits
        return replace(
            self,
            **kwargs,
        )
