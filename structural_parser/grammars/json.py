from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal
from typing import Optional
from typing import Union

from structural_parser.structures.dataclasses import field
from structural_parser.structures.dataclasses import resolve_types
from structural_parser.useful import end_of_string
from structural_parser.useful.separated_list import SepList
from structural_parser.useful.token import Token
from structural_parser.useful.token import token


@dataclass(frozen=True)
class Json:
    value: Union[JsonObject, JsonArray]


@dataclass(frozen=True)
class JsonObject:
    lbr: Token[Literal["{"]] = field(repr=False)
    members: Optional[SepList[JsonMember, Token[Literal[","]]]] = field()
    rbr: Token[Literal["}"]] = field(repr=False)


@dataclass(frozen=True)
class JsonMember:
    key: JsonString = field()
    colon: Token[Literal[":"]] = field(repr=False)
    value: JsonValue = field()


@dataclass(frozen=True)
class JsonArray:
    lbr: Token[Literal["["]] = field(repr=False)
    elements: Optional[SepList[JsonValue, Token[Literal[","]]]] = field()
    rbr: Token[Literal["]"]] = field(repr=False)


@dataclass(frozen=True)
class JsonValue:
    value: Union[JsonObject, JsonArray, JsonString, JsonNumber, JsonBoolean, JsonNull]


@dataclass(frozen=True)
class JsonString:
    value_with_quotes: str = token(matcher=re.compile(r'"[^"]*"'))


@dataclass(frozen=True)
class JsonNumber:
    value: Token[int] = token(matcher=re.compile(r"[1-9]\d*(?!\d)"), converter=int)


@dataclass(frozen=True)
class JsonBoolean:
    value: Token[Literal["true"]] | Token[Literal["false"]]


@dataclass(frozen=True)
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
    localns=locals()
)
