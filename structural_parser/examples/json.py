from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal
from typing import Optional
from typing import Union

from structural_parser.structures.dataclasses import field
from structural_parser.useful.separated_list import SepList


@dataclass
class Json:
    value: Union[JsonObject, JsonArray]


@dataclass
class JsonObject:
    lbr: Literal["{"] = field(repr=False)
    members: Optional[SepList[JsonMember, Literal[","]]]
    rbr: Literal["}"] = field(repr=False)


@dataclass
class JsonMember:
    key: JsonString = field()
    colon: Literal[":"] = field(repr=False)
    value: JsonValue = field()


@dataclass
class JsonArray:
    lbr: Literal["["] = field(repr=False)
    elements: Optional[SepList[JsonValue, Literal[","]]] = field()
    rbr: Literal["]"] = field(repr=False)


@dataclass
class JsonValue:
    value: Union[JsonObject, JsonArray, JsonString, JsonNumber, JsonBoolean, JsonNull]


@dataclass
class JsonString:
    open: Literal['"'] = field(repr=False)
    value: str = field(matcher=re.compile(r'[^"]*'))
    close: Literal['"'] = field(repr=False)


@dataclass
class JsonNumber:
    value: int = field(matcher=re.compile(r"\d+(?!\d)"), converter=int)


@dataclass
class JsonBoolean:
    value: Literal["true", "false"]


@dataclass
class JsonNull:
    value: Literal["null"]
