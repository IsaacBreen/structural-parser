from __future__ import annotations

import re
from dataclasses import Field
from typing import Generic

from delegatefn import delegate

from structural_parser.structures.dataclasses import dataclass
from structural_parser.structures.dataclasses import field
from structural_parser.utils.typing import T


@dataclass(frozen=True)
class Token(Generic[T]):
    leading_space: str = field(matcher=re.compile(r"[^\S\n\r]*"), repr=False)
    value: T = field()
    # trailing_space: str = field(matcher=re.compile(r"[^\S\n\r]*"), repr=False)


@delegate(field)
def make_token_class(
    leading_space_matcher: re.Pattern = re.compile(r"[^\S\n\r]*"), **kwargs
) -> type:
    @dataclass(frozen=True)
    class Token(Generic[T]):
        leading_space: str = field(matcher=leading_space_matcher, repr=False)
        value: T = field(**kwargs)
        # trailing_space: str = field(matcher=re.compile(r"[^\S\n\r]*"), repr=False)

    return Token


@delegate(field)
def token(
    leading_space_matcher: re.Pattern = re.compile(r"[^\S\n\r]*"), **kwargs
) -> Field:
    Token = make_token_class(leading_space_matcher=leading_space_matcher, **kwargs)
    return field(matcher=Token)
