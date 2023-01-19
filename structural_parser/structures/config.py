import re
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class Config:
    ignore: Optional[re.Pattern] = None
