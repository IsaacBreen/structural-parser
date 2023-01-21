import re
import types
import typing
from typing import TypeVar

from structural_parser.utils.dataclass_protocol import DataclassProtocol

RegisteredNode = TypeVar(
    "RegisteredNode",
    bound=types.GenericAlias | typing._GenericAlias | DataclassProtocol | types.UnionType | types.NoneType | re.Pattern
)
