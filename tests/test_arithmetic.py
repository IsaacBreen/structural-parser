from structural_parser.behaviors.cast import cast
from structural_parser.examples.arithmetic import ArithmeticExpression


def test_arithmetic_expression():
    cast(ArithmeticExpression, '1+2*3/(4+5)')
