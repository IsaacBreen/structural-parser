from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from structural_parser.structures.dataclasses import field
from structural_parser.useful.token import Token
from structural_parser.useful.token import token


@dataclass
class ArithmeticExpression:
    value: Sum | Term | Factor


@dataclass
class Sum:
    left: Term | Factor
    operator: Token[Literal["+", "-"]]
    right: Term | Factor | Sum


@dataclass
class Term:
    left: Factor
    operator: Token[Literal["*", "/"]]
    right: Term | Factor


@dataclass
class Factor:
    value: NestedExpression | Number


@dataclass
class NestedExpression:
    lbr: Token[Literal["("]]
    expression: ArithmeticExpression = field()
    rbr: Token[Literal[")"]]


@dataclass
class Number:
    value: Token[int] = token(matcher=re.compile(r"[1-9]\d*(?!\d)"), converter=int)
