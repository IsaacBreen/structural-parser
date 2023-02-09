from __future__ import annotations

from structural_parser.behavior.convert.builtins.dataclass import DataclassSequence
from structural_parser.behavior.convert.builtins.list import ListRepeat
from structural_parser.behavior.convert.builtins.literal import LiteralChoice
from structural_parser.behavior.convert.builtins.literal import LiteralLiteral
from structural_parser.behavior.convert.builtins.none import NoneTypeCombinator
from structural_parser.behavior.convert.builtins.regex import RegexLiteral
from structural_parser.behavior.convert.builtins.tuple import TupleRepeat
from structural_parser.behavior.convert.builtins.tuple import TupleSequence
from structural_parser.behavior.convert.builtins.union import UnionChoice
from structural_parser.utils.fndict import FnDict

convertor_registry = FnDict()

convertors = [
    DataclassSequence,
    TupleRepeat,
    TupleSequence,
    ListRepeat,
    UnionChoice,
    LiteralChoice,
    LiteralLiteral,
    NoneTypeCombinator,
    RegexLiteral,
]

for convertor in convertors:
    convertor_registry[convertor.__target_check__] = convertor
