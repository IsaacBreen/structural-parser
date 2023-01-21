from typing import NamedTuple
from typing import Type

import numpy as np
import pytest

from structural_parser.behaviors.cast_dataclass_as_string import cast_dataclass_instance_as_string
from structural_parser.behaviors.cast_string_as_dataclass.friendly import cast
from structural_parser.behaviors.utils.generate_random import generate_random_node
from structural_parser.grammars.arithmetic import ArithmeticExpression
from structural_parser.grammars.arithmetic import Factor
from structural_parser.grammars.arithmetic import NestedExpression
from structural_parser.grammars.arithmetic import Number
from structural_parser.grammars.arithmetic import Sum
from structural_parser.grammars.arithmetic import Term

Node = ArithmeticExpression | Sum | Term | Factor | NestedExpression | Number

from structural_parser.utils.typing import T


class TestCase(NamedTuple):
    start: Type[T]
    string: str
    expected: T


@pytest.mark.parametrize("rng_seed", [[rng_seed] for rng_seed in range(100)])
def test_random(rng_seed):
    rng = np.random.default_rng(rng_seed)
    node = generate_random_node(ArithmeticExpression, probs={Number: 0.5}, rng=rng)
    string = cast_dataclass_instance_as_string(node)
    cast_node = cast(ArithmeticExpression, string)
    assert node == cast_node
