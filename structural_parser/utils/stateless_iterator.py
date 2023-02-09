"""
Tools for stateless generators.

```python
from typing import *
from stateless_iterator import *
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


iterator = iter(NumbersStateless(5))
for i in iterator:
    print(i)

assert iterator.state == NumbersStateless(i_max=5, i=5)
```

Chaining stateless iterators:

```python
@dataclass(frozen=True)
class CrossProduct(IteratorState):
    state1: IteratorState
    state2: IteratorState
    initial_state1: IteratorState

    def __next__(self) -> StatelessIteratorResult:
        try:
            value1, state1 = next(self.state1)
        except StopIteration:
            value1, state1 = next(self.initial_state1)
            value2, state2 = next(self.state2)
            return StatelessIteratorResult((value1, value2), replace(self, state1=state1, state2=state2))
        else:
            # Get the next value from the second iterator, but don't add it.
            value2, _ = next(self.state2)
            return StatelessIteratorResult((value1, value2), replace(self, state1=state1))


state = CrossProduct(NumbersStateless(3), NumbersStateless(3), NumbersStateless(3))
for i in iter(state):
    print(i)
```

In some cases, the iterator depends on certain values that you don't want to store in the state, but rather pass in as
arguments. For example, if you want to iterate over all the possible ways to split a string into two parts, you might
not want to store the string in the state; it makes the state unnecessarily large.

```python
@dataclass(frozen=True)
class SplitString(IteratorState):
    string: str
    i: int = 0

    def __next__(self) -> StatelessIteratorResult:
        if self.i < len(self.string):
            return StatelessIteratorResult((self.string[:self.i], self.string[self.i:]), replace(self, i=self.i + 1))
        raise StopIteration


state = SplitString("abc")
for i in iter(state):
    print(i)
```

Instead, you can pass in the string as an argument to the iterator:

```python
@dataclass(frozen=True)
class SplitString(IteratorState):
    i: int = 0

    def __next__(self, string: str) -> StatelessIteratorResult:
        if self.i < len(string):
            return StatelessIteratorResult((string[:self.i], string[self.i:]), replace(self, i=self.i + 1))
        raise StopIteration


string = "abc"
state = SplitString()
while True:
    try:
        i, state = state.__next__(string)
    except StopIteration:
        break
    print(i)


for i in state.__iter__(string):
    print(i)
```
"""
from __future__ import annotations

from abc import ABCMeta
from abc import abstractmethod
from collections.abc import Iterator
from dataclasses import dataclass
from typing import Generic
from typing import Iterable
from typing import NamedTuple
from typing import TypeVar

from typing_extensions import Self

T = TypeVar("T")
S = TypeVar("S", bound="IteratorState")


class StatelessIteratorResult(NamedTuple, Generic[T, S]):
    """
    The result of a stateless iterator.
    """

    value: T
    state: S


@dataclass
class StatefulIterator(Generic[T, S], Iterator[T]):
    state: S[T]
    args: tuple
    kwargs: dict

    def __next__(self) -> Iterator[T]:
        value, self.state = self.state.__next__(*self.args, **self.kwargs)
        return value


class IteratorState(Generic[T], Iterator[StatelessIteratorResult[T, Self], Iterable[T]], metaclass=ABCMeta):
    """
    An iterator that can be used in a stateless manner.
    """

    @abstractmethod
    def __next__(self, *args, **kwargs) -> StatelessIteratorResult[T, Self]:
        """
        Returns the next value and the next state.
        """
        raise NotImplementedError

    def __iter__(self, *args, **kwargs) -> Iterator[T]:
        """
        Returns an iterator that can be used in a stateless manner.
        """
        return StatefulIterator(self, args, kwargs)
