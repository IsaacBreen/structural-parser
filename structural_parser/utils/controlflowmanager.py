from __future__ import annotations

from dataclasses import dataclass
from dataclasses import field
from dataclasses import replace
from typing import Optional
from typing import Sequence
from typing import TypeVar

from structural_parser.utils.debug.profile.hit import hits

T = TypeVar("T")
V = TypeVar("V")


class ImmutableList(Sequence[T]):
    def __init__(self, items: Sequence[T], _len: Optional[int] = None, copy: bool = True):
        if isinstance(items, ImmutableList):
            self._items = items._items
            self._len = items._len
        else:
            if copy or not isinstance(items, list):
                items = list(items)
            self._items = items
            self._len = len(items) if _len is None else _len

    @property
    def items(self) -> list[T]:
        return self._items[:self._len]

    def _is_in_range(self, index: int) -> bool:
        return -len(self) <= index < len(self)

    def __getitem__(self, index: int) -> T:
        if isinstance(index, slice):
            if not (index.start is None or index.start == 0 or index.start == -len(self)):
                return ImmutableList(self._items[index], copy=False)
            if index.stop is None:
                stop = 0
            elif index.stop < 0:
                stop = len(self) + index.stop
            else:
                stop = index.stop
            # Just update the length
            return ImmutableList(self._items, _len=stop, copy=False)
        elif isinstance(index, int):
            if not self._is_in_range(index):
                raise IndexError(f"Index {index} out of range for list of length {len(self)}")
            if index < 0:
                index = len(self) + index
            return self._items[index]
        else:
            raise TypeError(f"Index must be int or slice, not {type(index).__name__}")

    def __len__(self) -> int:
        return self._len

    def __repr__(self) -> str:
        return f"ImmutableList({self.items})"

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, ImmutableList):
            return NotImplemented
        return self.items == other.items

    def __hash__(self) -> int:
        # Hash 10 items evenly distributed across the list
        return hash((len(self), tuple(self[i] for i in range(0, len(self), len(self) // 10))))

    def append(self, item: T) -> ImmutableList[T]:
        if self._len == len(self._items):
            hits["ImmutableList.append no copy"] += 1
            items = self._items
        else:
            hits["ImmutableList.append copy"] += 1
            items = self._items[:len(self)]
        items.append(item)
        assert len(items) == len(self) + 1
        return ImmutableList(items, copy=False)

    def extend(self, items: Sequence[T]) -> ImmutableList[T]:
        if self._len == len(self._items):
            hits["ImmutableList.extend no copy"] += 1
            items = self._items
        else:
            hits["ImmutableList.extend copy"] += 1
            items = self._items[:len(self)]
            items.extend(items)
        assert len(items) == len(self) + len(items)
        return ImmutableList(items, copy=False)

    def pop(self) -> ImmutableList[T]:
        if len(self) == 0:
            raise IndexError("Cannot pop from an empty list")
        return ImmutableList(self._items, _len=len(self) - 1, copy=False)


@dataclass(frozen=True)
class ControlFlowManager:
    history: ImmutableList[int] = field(default=ImmutableList(()))
    cursor: int = field(default=-1)

    def __post_init__(self):
        if not -1 <= self.cursor < len(self.history):
            raise ValueError("Cursor out of bounds")
        object.__setattr__(self, "history", ImmutableList(self.history))

    def get(self) -> int:
        if not 0 <= self.cursor < len(self.history):
            raise ValueError("Cursor out of bounds")
        return self.history[self.cursor]

    def add(self) -> ControlFlowManager:
        if self.backtracking():
            raise ValueError("Cannot add when backtracking")
        hits["Append to history"] += 1
        hits["Append to history items total"] += len(self.history) + 1
        return self.replace(history=self.history.append(0))

    def next(self, branches: int) -> ControlFlowManager:
        if self.backtracking():
            return self.advance()
        else:
            return self.add().advance()

    def advance(self) -> ControlFlowManager:
        if self.cursor == len(self.history) - 1:
            raise ValueError("Cannot advance when cursor is at the end of the history")
        return self.replace(cursor=self.cursor + 1)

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
        return self.replace(history=self.history.pop().append(self.history[-1] + 1))

    def backtracking(self) -> bool:
        return not self.cursor == len(self.history) - 1

    def cursor_at_end(self) -> bool:
        return self.cursor == len(self.history) - 1

    def replace(self, history: ImmutableList[int] = None, cursor: int = None) -> ControlFlowManager:
        hits["ControlFlowManager.replace"] += 1
        return replace(
            self,
            history=history if history is not None else self.history,
            cursor=cursor if cursor is not None else self.cursor,
        )
