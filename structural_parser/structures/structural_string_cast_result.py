from typing import Generic, TypeVar

from dataclasses import dataclass

T = TypeVar("T")

@dataclass()
class StructuralStringCastResult(Generic[T]):
    value: T
    leftover: str
