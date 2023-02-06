from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field
from dataclasses import replace
from typing import Optional

History = int


@dataclass(frozen=True, slots=True, kw_only=True)
class ControlFlowManager:
    history: History = field(default=0)
    cursor: int = field(default=0)
    current_bits: int = field(default=1)

    def __post_init__(self) -> None:
        """
        Validate the instance after it has been created.
        """
        assert self.history >= 0, "history must be non-negative"
        assert self.current_bits >= 0, "current_bits must be non-negative"
        assert self.current_bits == 1, "current_bits must be equal to 1 (for now)"

    def alloc(self, bits: int) -> ControlFlowManager:
        """
        Allocate `bits` of control flow history.

        :param bits: The number of bits to allocate.
        :return: The updated instance of `ControlFlowManager`.
        """
        assert bits == 1, "bits must be equal to 1"
        return self.replace(current_bits=bits, cursor=self.cursor + bits)

    def get(self) -> int:
        """
        Get the current value of the control flow history.

        :return: The current value of the control flow history.
        """
        value = (self.history >> (self.cursor - self.current_bits)) & ((1 << self.current_bits) - 1)
        return value

    def backtrack_to(self, to: ControlFlowManager) -> ControlFlowManager:
        """
        Backtrack the control flow history to the given instance.

        :param to: The instance to backtrack to.
        :return: The updated instance of `ControlFlowManager`.
        """
        if to.history == self.history:
            return self
        return self.replace(cursor=to.cursor, current_bits=to.current_bits)

    def backtracking(self) -> bool:
        """
        Determine if the control flow history is backtracking.

        :return: `True` if the control flow history is backtracking, `False` otherwise.
        """
        return (self.history >> self.cursor) != 0

    def try_another(self) -> Optional[ControlFlowManager]:
        """
        Increment the left-most non-zero bit in the control flow history and discard everything after it.

        :return: The updated instance of `ControlFlowManager`.
        """
        cursor = self.cursor - 1
        while (self.history >> cursor) & 1 != 0:
            cursor -= 1
        history = (self.history + (1 << cursor)) & ((1 << (cursor + 1)) - 1)
        return self.replace(history=history, cursor=cursor + 1, current_bits=1)

    def can_try_another_subsequent_to(self, pos: int) -> bool:
        """
        Returns true if there is an unset bit between the given position and the cursor.

        :param pos: The position to check.
        :return: `True` if there is an unset bit between the given position and the cursor, `False` otherwise.
        """
        assert pos <= self.cursor
        return ((self.history >> pos) & ((1 << (self.cursor - pos)) - 1)) != ((1 << (self.cursor - pos)) - 1)

    def replace(
        self,
        history: Optional[History] = None,
        cursor: Optional[int] = None,
        current_bits: Optional[int] = None,
    ) -> ControlFlowManager:
        """
        Replace the current instance with a new instance.

        :param history: The new value of the control flow history.
        :param cursor: The new value of the cursor.
        :param current_bits: The new value of the current bits.
        :return: The updated instance of `ControlFlowManager`.
        """
        kwargs = {}
        if history is not None:
            kwargs["history"] = history
        if cursor is not None:
            kwargs["cursor"] = cursor
        if current_bits is not None:
            kwargs["current_bits"] = current_bits
        return replace(self, **kwargs)
