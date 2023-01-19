from __future__ import annotations

import re
from dataclasses import Field
from dataclasses import dataclass
from typing import Generic
from typing import Literal
from typing import TypeVar

from delegatefn import delegate

from structural_parser.structures.dataclasses import field
from structural_parser.utils.nothing import Nothing

T = TypeVar("T")



@dataclass(frozen=True)
class Token(Generic[T]):
    leading_space: str = field(matcher=re.compile(r"[^\S\n\r]*"), repr=False)
    value: T
    # trailing_space: str = field(matcher=re.compile(r"[^\S\n\r]*"), repr=False)


@delegate(field)
def token(**kwargs) -> Field:
    @dataclass(frozen=True)
    class Token(Generic[T]):
        leading_space: str = field(matcher=re.compile(r"[^\S\n\r]*"), repr=False)
        value: T = field(**kwargs)
        # trailing_space: str = field(matcher=re.compile(r"[^\S\n\r]*"), repr=False)

    return field(matcher=Token)

