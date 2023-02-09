from __future__ import annotations

import re
from typing import Literal
from typing import Union

from structural_parser.structures.dataclasses import dataclass
from structural_parser.useful.token import Token
from structural_parser.useful.token import token


@dataclass(frozen=True)
class ArithmeticExpression:
    value: Union[Sum, Term, Factor]


@dataclass(frozen=True)
class Sum:
    left: Union[Term, Factor]
    operator: Token[Literal["+", "-"]]
    right: Union[Term, Factor, Sum]


@dataclass(frozen=True)
class Term:
    left: Factor
    operator: Token[Literal["*", "/"]]
    right: Union[Term, Factor]


@dataclass(frozen=True)
class Factor:
    value: Union[NestedExpression, Number]


@dataclass(frozen=True)
class NestedExpression:
    lbr: Token[Literal["("]]
    expression: ArithmeticExpression
    rbr: Token[Literal[")"]]


@dataclass(frozen=True)
class Number:
    value: Token[int] = token(matcher=re.compile(r"[1-9]\d*(?!\d)"), converter=int)
