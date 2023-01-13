from typing import Generic

from attr import define

from structural_parser.behaviors.structural_string_cast import T


@define
class StructuralStringCastResult(Generic[T]):
    value: T
    leftover: str
