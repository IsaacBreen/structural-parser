"""
A rust-like Result type for Python.
"""
from __future__ import annotations

from typing import Callable
from typing import Generic
from typing import Optional
from typing import TypeVar

from structural_parser.structures.dataclasses import dataclass

T = TypeVar("T")
U = TypeVar("U")
E = TypeVar("E", bound=Exception)
F = TypeVar("F", bound=Exception)


@dataclass(frozen=True)
class FuncResult(Generic[T, E]):
    _value: Optional[T]
    _error: Optional[E]

    def unwrap(self) -> T:
        if self._error is not None:
            raise self._error
        return self._value

    def unwrap_or(self, default: T) -> T:
        if self._error is not None:
            return default
        return self._value

    def unwrap_or_else(self, func: Callable[[E], T]) -> T:
        if self._error is not None:
            return func(self._error)
        return self._value

    def map(self, func: Callable[[T], U]) -> FuncResult[U, E]:
        if self._error is not None:
            return self
        return FuncResult(func(self._value), None)

    def map_err(self, func: Callable[[E], F]) -> FuncResult[T, F]:
        if self._error is not None:
            return FuncResult(None, func(self._error))
        return self

    def expect(self, message: str) -> T:
        if self._error is not None:
            raise self._error
        return self._value

    def expect_err(self, message: str) -> E:
        if self._error is None:
            raise Exception(message)
        return self._error

    def is_ok(self) -> bool:
        return self._error is None

    def is_err(self) -> bool:
        return self._error is not None

    def ok(self) -> Optional[T]:
        return self._value

    def err(self) -> Optional[E]:
        return self._error


def err(error: E) -> FuncResult[T, E]:
    return FuncResult(None, error)


def ok(value: T) -> FuncResult[T, E]:
    return FuncResult(value, None)
