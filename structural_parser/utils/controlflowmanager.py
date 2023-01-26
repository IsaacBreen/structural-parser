from __future__ import annotations

from collections.abc import Iterator
from collections.abc import Sequence
from dataclasses import dataclass, field, replace
from typing import Generic
from typing import Literal
from typing import TypeVar

from structural_parser.utils.nothing import Nothing

T = TypeVar("T")
V = TypeVar("V")


@dataclass(frozen=True)
class ControlFlowManager:
    history: tuple[int, ...] = field(default=())
    mode: Literal["normal", "backtrack"] = field(default="normal")

    def get_choice(self) -> tuple[int, ControlFlowManager]:
        if self.mode == "normal":
            # Make a choice and add it to the history
            return 0, replace(self, history=self.history + (0,))
        elif self.mode == "backtrack":
            if len(self.history) == 0:
                raise ValueError("Cannot backtrack when there is no history")
            elif len(self.history) == 1:
                # This is the only choice. Increment it and change the mode to normal.
                return self.history[0] + 1, replace(self, history=(self.history[0] + 1,), mode="normal")
            else:
                # There are other choices left to backtrack to before we're done. Just pop the last choice off the history.
                return self.history[-1], replace(self, history=self.history[:-1])
        else:
            raise ValueError(f"Unknown mode {self.mode}")

    def replace(self, history: tuple[int, ...] = Nothing, mode: Literal["normal", "backtrack"] = Nothing) -> ControlFlowManager:
        return ControlFlowManager(
            history=history if history is not Nothing else self.history,
            mode=mode if mode is not Nothing else self.mode,
        )