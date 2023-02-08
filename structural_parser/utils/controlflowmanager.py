from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field
from dataclasses import replace
from typing import Optional


@dataclass(frozen=True, slots=True, kw_only=True)
class ControlFlowManager:
    history: list[int] = field(default_factory=list)
    cursor: int = field(default=0)

    def __post_init__(self) -> None:
        """
        Validate the instance after it has been created.
        """
        assert all(x >= 0 for x in self.history), "history must be non-negative"

    def alloc(self, bits: int) -> ControlFlowManager:
        """
        Allocate `bits` of control flow history.

        :param bits: The number of bits to allocate.
        :return: The updated instance of `ControlFlowManager`.
        """
        if self.cursor < len(self.history):
            return self.replace(cursor=self.cursor + 1)
        return self.replace(history=self.history + [0], cursor=self.cursor + 1)

    def get(self, index: Optional[int] = None) -> int:
        """
        Get the current value of the control flow history.

        :param index: The index of the value to get.
        :return: The current value of the control flow history.
        """
        if index is not None:
            return self.history[index]
        return self.history[self.cursor - 1]

    def set(self, value: int, index: Optional[int] = None) -> ControlFlowManager:
        """
        Set the current value of the control flow history.

        :param value: The new value of the control flow history.
        :return: The updated instance of `ControlFlowManager`.
        """
        history = self.history.copy()
        history[-1] = value
        return self.replace(history=history)

    def increment(self, index: Optional[int] = None) -> ControlFlowManager:
        """
        Increment the current value of the control flow history.

        :return: The updated instance of `ControlFlowManager`.
        """
        return self.set(self.get(index) + 1, index)

    def forget_subsequent(self, index: Optional[int] = None) -> ControlFlowManager:
        """
        Forget all subsequent values of the control flow history.

        :return: The updated instance of `ControlFlowManager`.
        """
        if index is not None:
            assert index < self.cursor
            return self.replace(history=self.history[: index + 1])
        return self.replace(history=self.history[: self.cursor])

    def backtrack(self, steps: int = 1) -> ControlFlowManager:
        """
        Backtrack the control flow history by `steps`.

        :param steps: The number of steps to backtrack.
        :return: The updated instance of `ControlFlowManager`.
        """
        return self.replace(cursor=self.cursor - steps)

    def backtrack_to(self, to: ControlFlowManager) -> ControlFlowManager:
        """
        Backtrack the control flow history to the given instance.

        :param to: The instance to backtrack to.
        :return: The updated instance of `ControlFlowManager`.
        """
        return self.replace(cursor=to.cursor)

    def has_prescribed_future(self) -> bool:
        return len(self.history) > self.cursor

    def backtracking(self) -> bool:
        """
        Determine if the control flow history is backtracking.

        :return: `True` if the control flow history is backtracking, `False` otherwise.
        """
        return self.cursor != len(self.history)

    def replace(
        self,
        history: Optional[list[int]] = None,
        cursor: Optional[int] = None,
    ) -> ControlFlowManager:
        """
        Replace the current instance with a new instance.
        :param history: The new value of the control flow history.
        :param cursor: The new value of the cursor.
        :param current_bits: The new value of the current bits.
        :return: The updated instance of `ControlFlowManager`.
        :return: `True` if the control flow history is backtracking, `False` otherwise.
        """
        kwargs = {}
        if history is not None:
            kwargs["history"] = history
        if cursor is not None:
            kwargs["cursor"] = cursor
        return replace(self, **kwargs)
