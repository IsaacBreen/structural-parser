from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List, Optional, Union, Literal

from structural_parser.structures.dataclasses import field


@dataclass
class Json:
    value: Union[JsonObject, JsonArray]


@dataclass
class JsonObject:
    lbr: Literal["{"] = field(repr=False)
    members: Optional[List[JsonMember]] = field()
    rbr: Literal["}"] = field(repr=False)


@dataclass
class JsonMember:
    key: JsonString = field()
    colon: Literal[":"] = field(repr=False)
    value: JsonValue = field()


@dataclass
class JsonArray:
    lbr: Literal["["] = field(repr=False)
    elements: Optional[List[JsonValue]] = field()
    rbr: Literal["]"] = field(repr=False)


@dataclass
class JsonValue:
    value: Union[JsonObject, JsonArray, JsonString, JsonNumber, JsonBoolean, JsonNull]


@dataclass
class JsonString:
    value: str = field(matcher=re.compile(r'"(?:\\.|[^"\\])*"', re.DOTALL), converter=lambda s: s[1:-1])


@dataclass
class JsonNumber:
    value: int = field(matcher=re.compile(r"\d+(?!\d)"), converter=int)


@dataclass
class JsonBoolean:
    value: Literal["true", "false"]


@dataclass
class JsonNull:
    value: Literal["null"]
