from __future__ import annotations

import textwrap
from abc import ABCMeta
from collections.abc import MutableMapping
from dataclasses import dataclass
from dataclasses import field
from typing import Callable
from typing import Iterator
from typing import Optional
from typing import TypeVar

from structural_parser.utils.singleton import singleton

Query = TypeVar("Query")
KeyFn = Callable[[Query], bool]
Value = TypeVar("Value")
Cache = TypeVar("Cache")

CACHE_MISS, _ = singleton("CACHE_MISS")


class _FnDictBase(MutableMapping[KeyFn, Value], metaclass=ABCMeta):
    """
    A base class that provides the implementation for a dictionary-like object that uses callable objects as keys.

    This class is intended to be subclassed, and not to be instantiated directly.

    Subclasses must provide values for the following class variables:
        items: A dictionary where the keys are callable objects and the values are any type.
        cache: An optional cache object that is used to store results for the query function.
        cachefn: An optional function that is used to map query objects to cache keys.
        pedantic: A boolean indicating whether to check for multiple matches when using the query function.
    """

    items: dict[KeyFn, Value] = field(default_factory=dict)
    cache: Optional[Cache] = field(default=None, repr=False, compare=False)
    cachefn: Optional[Callable[[Query], Value]] = field(default=None, repr=False, compare=False)
    pedantic: bool = field(default=True, repr=True, compare=True)

    def __post_init__(self) -> None:
        """
        Initialize the object and check that cache and cachefn are set together.
        """
        if (self.cache is None) != (self.cachefn is None):
            raise ValueError("If one of cache or cachefn is set, the other must also be set")

    def __setitem__(self, keyfn: KeyFn, value: Value) -> None:
        """
        Add an item to the dictionary, with the specified callable object as key and the specified value.

        :param keyfn: The callable object to be used as key.
        :param value: The value to be associated with the key.
        """
        self.items[keyfn] = value

    def __delitem__(self, keyfn: KeyFn) -> None:
        """
        Remove the item from the dictionary associated with the specified key.

        :param keyfn: The key of the item to be removed.
        """
        del self.items[keyfn]

    def __getitem__(self, keyfn: KeyFn) -> Value:
        """
        Get the item from the dictionary associated with the specified key.

        :param keyfn: The key of the item to be retrieved.
        :return: The value associated with the specified key.
        """
        return self.query(keyfn)

    def __len__(self) -> int:
        """
        Get the number of items in the dictionary.

        :return: The number of items in the dictionary.
        """
        return len(self.items)

    def __iter__(self) -> Iterator[Value]:
        """
        Get an iterator over the items in the dictionary.

        :return: An iterator over the items in the dictionary.
        """
        return iter(self.items.values())

    def __contains__(self, keyfn: KeyFn) -> bool:
        """
        Check if the specified key is in the dictionary.

        :param keyfn: The key to check for.
        :return: True if the key is in the dictionary, False otherwise.
        """
        try:
            self[keyfn]
            return True
        except KeyError:
            return False

    def assert_at_most_one_match(self, query: Query) -> None:
        """
        Assert that at most one keyfn returns True when called with the query.

        :param query: The query object to be used.
        """
        already_matched = False
        for keyfn in self.items:
            if keyfn(query):
                if already_matched:
                    raise ValueError(f"More than one keyfn in {self} returned True when called with {query}")
                already_matched = True

    def query(self, query: Query) -> Value:
        """
        Get the value corresponding to the first keyfn that returns True when called with the query.

        :param query: The query object to be used.
        :return: The value associated with the first keyfn that returns True when called with the query.
        """
        if self.pedantic:
            self.assert_at_most_one_match(query)

        # Check if the query is in the cache
        if self.cache is not None:
            assert self.cachefn is not None
            try:
                return self.cache[self.cachefn(query)]
            except KeyError:
                pass

        # If not, find the first keyfn that returns True when called with the query
        for keyfn, value in self.items.items():
            if keyfn(query):
                # If there is a cache, add the query to it
                if self.cache is not None:
                    assert self.cachefn is not None
                    self.cache[self.cachefn(query)] = value
                return value

        raise KeyError(f"No keyfn for {query!r} in {textwrap.shorten(str(self), width=100)}")


@dataclass
class FnDict(_FnDictBase[Query, Value, Cache]):
    """
    A generalisation of a dictionary that supports more functions as keys.

    This is useful for, for example, a dictionary that supports types as keys, where an item can be retrieved by
    passing in a type that is a subclass of the keyfn type.
    """

    items: dict[KeyFn, Value] = field(default_factory=dict)
    cache: Optional[Cache] = field(default=None, repr=False, compare=False)
    cachefn: Optional[Callable[[Query], Value]] = field(default=None, repr=False, compare=False)
    pedantic: bool = field(default=True, repr=True, compare=True)


@dataclass(frozen=True)
class FrozenFnDict(_FnDictBase[Query, Value, Cache]):
    """
    A generalisation of a dictionary that supports more functions as keys.

    This is a frozen version of the FnDict, which means that it is immutable. This is useful for, for example, a
    dictionary that supports types as keys, where an item can be retrieved by passing in a type that is a subclass of
    the keyfn type.
    """

    items: dict[KeyFn, Value] = field(default_factory=dict)
    cache: Optional[Cache] = field(default=None, repr=False, compare=False)
    cachefn: Optional[Callable[[Query], Value]] = field(default=None, repr=False, compare=False)
    pedantic: bool = field(default=True, repr=True, compare=True)

    def set(self, keyfn: KeyFn, value: Value) -> "FrozenFnDict[Query, Value, Cache]":
        """
        Return a new FrozenFnDict with the given keyfn and value added.

        :param keyfn: The callable object to be used as key.
        :param value: The value to be associated with the key.
        :return: A new FrozenFnDict with the given keyfn and value added.
        """
        return FrozenFnDict(self.items | {keyfn: value}, self.cache, self.cachefn, self.pedantic)

    def remove(self, keyfn: KeyFn) -> "FrozenFnDict[Query, Value, Cache]":
        """
        Return a new FrozenFnDict with the given keyfn removed.

        :param keyfn: The key of the item to be removed.
        :return: A new FrozenFnDict with the given keyfn removed.
        """
        return FrozenFnDict(
            {k: v for k, v in self.items.items() if k != keyfn}, self.cache, self.cachefn, self.pedantic
        )

    def query(self, query: Query) -> Value:
        """
        Get the value corresponding to the first keyfn that returns True when called with the query.

        The frozen version of this method also caches misses.

        :param query: The query object to be used.
        :return: The value associated with the first keyfn that returns True when called with the query.
        """
        try:
            value = super().query(query)
        except KeyError:
            value = CACHE_MISS
            if self.cache is not None:
                assert self.cachefn is not None
                self.cache[self.cachefn(query)] = value
        if value is CACHE_MISS:
            raise KeyError(f"No keyfn in {self} returned True when called with {query}")
        return value
