from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field
from dataclasses import replace
from typing import Optional


@dataclass(frozen=True, slots=True, kw_only=True)
class ControlFlowManager:
    history: list[int] = field(default_factory=list)
    cursor: int = field(default=0)
    head: int = field(default=0)

    def __post_init__(self) -> None:
        """
        Validate the instance after it has been created.
        """
        assert self.cursor <= self.head <= len(self.history)
        object.__setattr__(self, "history", self.history.copy())

    def alloc(self, bits: int) -> ControlFlowManager:
        """
        Allocate `bits` of control flow history.

        :param bits: The number of bits to allocate.
        :return: The updated instance of `ControlFlowManager`.
        """
        head = self.head
        if self.cursor >= self.head:
            self.history.append(0)
            head += 1
        return self.replace(cursor=self.cursor + 1, head=head)

    def get(self, cursor: Optional[int] = None) -> int:
        """
        Get the current value of the control flow history.

        :param index: The index of the value to get.
        :return: The current value of the control flow history.
        """
        if cursor is None:
            cursor = self.cursor
        assert cursor >= self.cursor
        return self.history[cursor - 1]

    def set(self, value: int, cursor: Optional[int] = None) -> ControlFlowManager:
        """
        Set the current value of the control flow history.

        :param value: The new value of the control flow history.
        :return: The updated instance of `ControlFlowManager`.
        """
        if cursor is None:
            cursor = self.cursor
        assert cursor >= self.cursor
        self.history[cursor - 1] = value
        return self.replace()

    def increment(self, cursor: Optional[int] = None) -> ControlFlowManager:
        """
        Increment the current value of the control flow history.

        :return: The updated instance of `ControlFlowManager`.
        """
        return self.set(self.get(cursor) + 1, cursor)

    def forget_subsequent(self, cursor: Optional[int] = None) -> ControlFlowManager:
        """
        Forget all subsequent values of the control flow history.

        :return: The updated instance of `ControlFlowManager`.
        """
        if cursor is None:
            cursor = self.cursor
        assert cursor >= self.cursor
        del self.history[cursor:]
        return self.replace(head=min(self.head, cursor))

    def backtrack(self, steps: int = 1) -> ControlFlowManager:
        """
        Backtrack the control flow history by `steps`.

        :param steps: The number of steps to backtrack.
        :return: The updated instance of `ControlFlowManager`.
        """
        return self.replace(cursor=self.cursor - steps)

    def backtrack_to_cursor(self, cursor: int) -> ControlFlowManager:
        """
        Backtrack the control flow history to the given cursor.

        :param index: The cursor to backtrack to.
        :return: The updated instance of `ControlFlowManager`.
        """
        return self.replace(cursor=cursor)

    def backtrack_to(self, to: ControlFlowManager) -> ControlFlowManager:
        """
        Backtrack the control flow history to the given instance.

        :param to: The instance to backtrack to.
        :return: The updated instance of `ControlFlowManager`.
        """
        assert to.cursor <= self.cursor
        return self.replace(cursor=to.cursor)

    def has_prescribed_future(self) -> bool:
        return self.head > self.cursor

    def backtracking(self) -> bool:
        """
        Determine if the control flow history is backtracking.

        :return: `True` if the control flow history is backtracking, `False` otherwise.
        """
        return self.cursor != self.head

    def replace(
        self,
        history: Optional[list[int]] = None,
        cursor: Optional[int] = None,
        head: Optional[int] = None,
    ) -> ControlFlowManager:
        """
        Replace the current instance with a new instance.
        :param history: The new value of the control flow history.
        :param cursor: The new value of the cursor.
        :param head: The new value of the head.
        :return: The updated instance of `ControlFlowManager`.
        """
        kwargs = {}
        if history is not None:
            kwargs["history"] = history
        if cursor is not None:
            kwargs["cursor"] = cursor
        if head is not None:
            kwargs["head"] = head
        return replace(self, **kwargs)
