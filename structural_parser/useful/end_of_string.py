from __future__ import annotations

import re

from structural_parser.structures.dataclasses import dataclass
from structural_parser.structures.dataclasses import field


@dataclass
class EndOfString:
    trailing_space: str = field(matcher=re.compile(r"\s*\Z"), repr=False)
