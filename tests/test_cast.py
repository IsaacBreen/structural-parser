from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
from typing import NamedTuple
from typing import Optional
from typing import Type
from typing import TypeVar

import pytest

from structural_parser.behaviors.cast import cast
from structural_parser.structures.dataclasses import resolve_types


T = TypeVar("T")

class TestCase(NamedTuple):
    cls: Type[T]
    string: str
    expected: T
    description: Optional[str] = None


test_cases = []

@dataclass
class X:
    x: tuple[X, Literal['a']] | Literal['b']

    def __post_init__(self):
        assert isinstance(self.x, tuple) and isinstance(self.x[0], X) and self.x[1] == 'a' or self.x == 'b'


def make_expected(num_a: int):
    if num_a == 0:
        return X(x='b')
    else:
        return X(x=(make_expected(num_a - 1), 'a'))


test_cases.extend(
    [
        TestCase(
            cls=X,
            string="b" + "a" * i,
            expected=make_expected(i),
            description=f"Test {i} 'a's",
        )
        for i in range(10)
    ]
)



@pytest.mark.parametrize("cls,string,expected,description", test_cases)
def test_cast(cls: Type[T], string: str, expected: T, description: Optional[str]):
    cls = resolve_types(cls)
    result = cast(cls, string)
    assert result == expected, description
