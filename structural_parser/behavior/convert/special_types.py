from __future__ import annotations

import re
import sys
import types
import typing

from structural_parser.utils.dataclass_protocol import DataclassProtocol

RegisteredNode = typing.Union[types.GenericAlias, typing._GenericAlias, DataclassProtocol, type(None), re.Pattern]

if sys.version_info >= (3, 10):
    RegisteredNode = typing.Union[RegisteredNode, types.UnionType]
