from __future__ import annotations

import logging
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
    cursor_max: int = field(default=0)
    did_backtrack: bool = field(default=False)
    MAX_HISTORY_SIZE_SO_FAR: ClassVar[int] = 1024

    def __post_init__(self):
        assert self.cursor >= 0
        assert self.current_branches >= 0
        assert self.current_bits >= 0
        assert self.cursor_max >= 0
        assert self.cursor <= self.cursor_max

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
        assert to.history & ((1 << to.cursor) - 1) == self.history & ((1 << to.cursor) - 1)
        return self.replace(cursor=to.cursor, current_branches=to.current_branches, current_bits=to.current_bits, did_backtrack=True)


    def prepare_to_be_arg(self) -> ControlFlowManager:
        return self.replace(cursor_max=self.cursor, did_backtrack=False)

    def prepare_to_be_return(self, arg: ControlFlowManager) -> ControlFlowManager:
        return self.replace(cursor_max=max(self.cursor_max, arg.cursor_max), did_backtrack=self.did_backtrack or arg.did_backtrack)

    def prepare_to_replay_from(self, other: ControlFlowManager) -> ControlFlowManager:
        return self.track_to(other).replace(cursor_max=other.cursor_max, did_backtrack=other.did_backtrack)

    def replace_history(self, other: ControlFlowManager) -> ControlFlowManager:
        return self.replace(history=other.history)

    def forget_subsequent(self) -> ControlFlowManager:
        return self.replace(history=self.history & ((1 << self.cursor) - 1))

    def can_increment_current(self) -> bool:
        return self.get() + 1 < self.current_branches

    def increment_current(self) -> ControlFlowManager:
        if not self.can_increment_current():
            raise ValueError("Cannot increment current")
        if self.history.__sizeof__() > type(self).MAX_HISTORY_SIZE_SO_FAR:
            logging.warning(f"History is getting large: {self.history.__sizeof__()} bytes")
            type(self).MAX_HISTORY_SIZE_SO_FAR = self.history.__sizeof__() * 2

        return self.replace(history=self.history + (1 << (self.cursor - self.current_bits)))

    def cursor_at_end(self) -> bool:
        return (self.history >> self.cursor) == 0

    def backtracking(self) -> bool:
        return not self.cursor_at_end()

    def relative_to(self, pos: int) -> ControlFlowManager:
        assert pos <= self.cursor
        assert pos <= self.cursor_max
        return self.replace(history=self.history >> pos, cursor=self.cursor - pos, cursor_max=self.cursor_max - pos)

    def consistent(self, other_before: ControlFlowManager, other_after: ControlFlowManager) -> bool:
        """
        Compares the corresponding parts of two control flow histories to see if they are consistent.
        """

        # Discard the past
        self_relative = self.relative_to(self.cursor)
        other_before_relative = other_before.relative_to(other_before.cursor)
        other_after_relative = other_after.relative_to(other_before.cursor)

        # The self's history must be equal to the other's before history up to the other after's cursor max
        was_accessed_mask = (1 << other_after_relative.cursor_max) - 1
        self_history_masked = self_relative.history & was_accessed_mask
        other_before_history_masked = other_before_relative.history & was_accessed_mask
        return self_history_masked == other_before_history_masked

    def splice(self, other_before: ControlFlowManager, other_after: ControlFlowManager) -> ControlFlowManager:
        """
        Splices the corresponding parts of two control flow histories to see if they are consistent.
        """
        if not self.consistent(other_before, other_after):
            raise ValueError("Cannot splice inconsistent histories")
        # Discard the past
        self_relative = self.relative_to(self.cursor)
        other_before_relative = other_before.relative_to(other_before.cursor)
        other_after_relative = other_after.relative_to(other_before.cursor)

        # Discard the irrelevant parts of the future
        relevance_mask = (1 << other_after_relative.cursor_max) - 1
        self_history = self_relative.history & relevance_mask
        other_before_history = other_before_relative.history & relevance_mask
        other_after_history = other_after_relative.history & relevance_mask

        # Construct the spliced history
        spliced_history = 0

        # It must inherit the self's history up to the cursor
        spliced_history |= self_history & ((1 << self_relative.cursor) - 1)

        # It must take the other's after history from its before cursor to its after cursor and place it after the
        # self's cursor
        displacement = other_after_relative.cursor - other_before_relative.cursor
        other_after_part = other_after_history & ((1 << displacement) - 1)
        spliced_history |= other_after_part << self_relative.cursor

        # The self's new cursor position is its cursor plus the displacement
        new_cursor = self.cursor + displacement
        new_cursor_max = max(self.cursor_max, self.cursor + other_after_relative.cursor_max)

        if not other_after.did_backtrack:
            # If there were no backtracks, then we would not have to add anything else. But there were backtracks, so we
            # need to preserve the self's history after its new cursor.
            spliced_history |= (self_history >> new_cursor) << new_cursor

        return self.replace(
            history=spliced_history,
            cursor=new_cursor,
            current_branches=other_after.current_branches,
            current_bits=other_after.current_bits,
            cursor_max=new_cursor_max,
            did_backtrack=self.did_backtrack or other_after.did_backtrack,
        )

    def is_consistent_with_being_a_past_of(self, future: ControlFlowManager) -> bool:
        """
        Checks if this control flow history is consistent with being a descendant of the other control flow history.
        """
        if self.cursor > future.cursor:
            return False

        # Discard history beyond self.cursor
        mask = (1 << self.cursor) - 1

        return (self.history & mask) == (future.history & mask)

    def replace(
        self,
        history: Optional[int] = None,
        cursor: Optional[int] = None,
        current_branches: Optional[int] = None,
        current_bits: Optional[int] = None,
        cursor_max: Optional[int] = None,
        did_backtrack: Optional[bool] = None,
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
        if cursor_max is None and cursor is not None:
            kwargs["cursor_max"] = max(self.cursor_max, cursor)
        elif cursor_max is not None:
            kwargs["cursor_max"] = cursor_max
        if did_backtrack is not None:
            kwargs["did_backtrack"] = did_backtrack
        return replace(
            self,
            **kwargs,
        )
    #
    # def __repr__(self) -> str:
    #     return f"ControlFlowManager(history={bin(self.history)!r}, cursor={self.cursor!r}, current_branches={self.current_branches!r}, current_bits={self.current_bits!r}, cursor_max={self.cursor_max!r}, did_backtrack={self.did_backtrack!r})"
    #
    # def __rich_repr__(self) -> str:
    #     yield repr(bin(self.history))
    #     yield repr(self.cursor)
    #     yield repr(self.current_branches)
    #     yield repr(self.current_bits)
    #     yield repr(self.cursor_max)
    #     yield repr(self.did_backtrack)
    #
