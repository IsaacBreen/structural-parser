from __future__ import annotations

import re
from dataclasses import dataclass
from functools import partial
from typing import Literal
from typing import Optional
from typing import Union

from structural_parser.structures.dataclasses import field
from structural_parser.useful.separated_list import SepList
from structural_parser.useful.token import make_token_class
from structural_parser.useful.token import token
from structural_parser.utils.resolve_types import resolve_types

Token = make_token_class(leading_space_matcher=re.compile(r"\s*"), repr=False)
token = partial(token, leading_space_matcher=re.compile(r"\s*"))


@dataclass(frozen=True, slots=True)
class Json:
    value: Union[JsonObject, JsonArray]


@dataclass(frozen=True, slots=True)
class JsonObject:
    lbr: Token[Literal["{"]] = field(repr=False)
    members: Optional[SepList[JsonMember, Token[Literal[","]]]] = field()
    rbr: Token[Literal["}"]] = field(repr=False)


@dataclass(frozen=True, slots=True)
class JsonMember:
    key: JsonString = field()
    colon: Token[Literal[":"]] = field(repr=False)
    value: JsonValue = field()


@dataclass(frozen=True, slots=True)
class JsonArray:
    lbr: Token[Literal["["]] = field(repr=False)
    elements: Optional[SepList[JsonValue, Token[Literal[","]]]] = field()
    rbr: Token[Literal["]"]] = field(repr=False)


@dataclass(frozen=True, slots=True)
class JsonValue:
    value: Union[JsonObject, JsonArray, JsonString, JsonNumber, JsonBoolean, JsonNull]


@dataclass(frozen=True, slots=True)
class JsonString:
    value_with_quotes: str = token(matcher=re.compile(r'"[^"]*"'))


@dataclass(frozen=True, slots=True)
class JsonNumber:
    value: JsonFloat | JsonInteger


@dataclass(frozen=True, slots=True)
class JsonFloat:
    value: Token[float] = token(
        matcher=re.compile(r"-?(([1-9]\d*|0)\.\d*|(\.\d+))(e[+-]?\d+)?|inf"),
        converter=float,
    )


@dataclass(frozen=True, slots=True)
class JsonInteger:
    value: Token[int] = token(matcher=re.compile(r"-?((0|[1-9]\d*))"), converter=int)


@dataclass(frozen=True, slots=True)
class JsonBoolean:
    value: Token[Literal["true"]] | Token[Literal["false"]]


@dataclass(frozen=True, slots=True)
class JsonNull:
    value: Token[Literal["null"]]


resolve_types(
    JsonNull,
    JsonBoolean,
    JsonNumber,
    JsonString,
    JsonValue,
    JsonArray,
    JsonMember,
    JsonObject,
    Json,
    globalns=globals(),
    localns=locals(),
)
