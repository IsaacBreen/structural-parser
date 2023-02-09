from __future__ import annotations
import re
import types
import typing

from structural_parser.utils.dataclass_protocol import DataclassProtocol

RegisteredNode = types.GenericAlias | typing._GenericAlias | DataclassProtocol | types.UnionType | type(
    types.NoneType
) | re.Pattern
