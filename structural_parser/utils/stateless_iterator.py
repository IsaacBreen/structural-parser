"""
Tools for stateless generators.

```python
from typing import *
from stateless_generator import *
from dataclasses import dataclass


def numbers(n: int):
    for i in range(n):
        yield i


for i in numbers(5):
    print(i)


@dataclass(frozen=True)
class NumbersStateless(IteratorState):
    i_max: int
    i: int = 0


    def __next__(self) -> StatelessIteratorResult:
        if self.i < self.i_max:
            return StatelessIteratorResult(self.i, replace(self, i=self.i + 1))
        raise StopIteration


state = NumbersStateless(5)
while True:
    try:
        i, state = next(state)
    except StopIteration:
        break
    print(i)


state = NumbersStateless(5)
while (result := next(state, None)) is not None:
    i, state = result
    print(i)


for i in stateful_iter(NumbersStateless(5)):
    print(i)
```

Chaining stateless iterators:

```python
@dataclass(frozen=True)
class CrossProduct(IteratorState):
    initial_state1: IteratorState
    state1: IteratorState
    state2: IteratorState

    def __next__(self) -> StatelessIteratorResult:
        try:
            value1, state1 = next(self.state1)
        except StopIteration:
            state1 = self.initial_state1
            value1, state1 = next(state1)
        value2, state2 = next(self.state2)
        return StatelessIteratorResult((value1, value2), replace(self, state1=state1, state2=state2))


state = CrossProduct(NumbersStateless(2), NumbersStateless(2), NumbersStateless(2))
for i, state in stateful_iter(state):
    print(i)
```
"""
from __future__ import annotations

from abc import ABCMeta
from collections.abc import Iterator
from typing import Generic
from typing import NamedTuple
from typing import Self
from typing import Tuple
from typing import TypeVar

T = TypeVar("T")
S = TypeVar("S", bound="IteratorState")


class IteratorState(Generic[T], Iterator[Tuple[T, Self]], metaclass=ABCMeta):
    """
    An iterator that can be used in a stateless manner.
    """

    def __next__(self) -> StatelessIteratorResult[T, Self]:
        """
        Returns the next value and the next state.
        """
        raise NotImplementedError


class StatelessIteratorResult(NamedTuple):
    """
    The result of a stateless iterator.
    """

    value: T
    state: S


def stateful_iter(state: S[T]) -> Iterator[Tuple[T, S[T]]]:
    """
    Iterates over a stateless iterator.
    """
    while True:
        try:
            value, state = next(state)
        except StopIteration:
            break
        sent = yield value
        assert sent is None
