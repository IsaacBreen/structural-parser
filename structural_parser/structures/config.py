import re
from typing import Optional
from dataclasses import dataclass

@dataclass(frozen=True)
class Config:
    # ignore: Optional[re.Pattern] = re.compile("[^\S\n\r]*")
    ignore: Optional[re.Pattern] = None