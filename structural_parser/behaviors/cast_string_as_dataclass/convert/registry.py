from __future__ import annotations
from structural_parser.behaviors.cast_string_as_dataclass.convert.builtins import DataclassSequence
from structural_parser.behaviors.cast_string_as_dataclass.convert.builtins import ListRepeat
from structural_parser.behaviors.cast_string_as_dataclass.convert.builtins import LiteralChoice
from structural_parser.behaviors.cast_string_as_dataclass.convert.builtins import LiteralLiteral
from structural_parser.behaviors.cast_string_as_dataclass.convert.builtins import NoneTypeCombinator
from structural_parser.behaviors.cast_string_as_dataclass.convert.builtins import RegexLiteral
from structural_parser.behaviors.cast_string_as_dataclass.convert.builtins import TupleRepeat
from structural_parser.behaviors.cast_string_as_dataclass.convert.builtins import TupleSequence
from structural_parser.behaviors.cast_string_as_dataclass.convert.builtins import UnionChoice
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
