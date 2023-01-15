from structural_parser.behaviors.structural_cast import cast
from structural_parser.examples.arithmetic import ArithmeticExpression


def test_arithmetic_expression():
     cast('1+2*3/(4+5)', ArithmeticExpression)
