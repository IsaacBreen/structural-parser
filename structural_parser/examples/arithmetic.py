from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from structural_parser.structures.dataclasses import field


@dataclass
class ArithmeticExpression:
    value: Sum | Term | Factor


@dataclass
class Sum:
    left: Term | Factor
    operator: Literal["+", "-"]
    right: Term | Factor | Sum


@dataclass
class Term:
    left: Factor
    operator: Literal["*", "/"]
    right: Term | Factor


@dataclass
class Factor:
    value: NestedExpression | Number


@dataclass
class NestedExpression:
    lbr: Literal["("] = field(repr=False)
    expression: ArithmeticExpression = field()
    rbr: Literal[")"] = field(repr=False)


@dataclass
class Number:
    value: int = field(matcher=re.compile(r"\d+(?!\d)"), converter=int)
