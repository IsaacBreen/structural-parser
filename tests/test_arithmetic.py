import numpy as np
from typing import NamedTuple
from typing import Type

from typing_inspect import *

from structural_parser.behaviors.cast_dataclass_as_string import cast_dataclass_instance_as_string
from structural_parser.behaviors.cast_string_as_dataclass import cast
from structural_parser.behaviors.utils.generate_random import generate_random_node
from structural_parser.examples.arithmetic import ArithmeticExpression, Sum, Term, Factor, NestedExpression, Number

Node = ArithmeticExpression | Sum | Term | Factor | NestedExpression | Number

T = TypeVar("T")

np.random.seed(0)

class TestCase(NamedTuple):
    start: Type[T]
    string: str
    expected: T


def test_random():
    for _ in range(100):
        node = generate_random_node(ArithmeticExpression, probs={Number: 0.5})
        string = cast_dataclass_instance_as_string(node)
        cast_node = cast(ArithmeticExpression, string)
        assert node == cast_node