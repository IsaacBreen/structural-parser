import re
from typing import Optional
from dataclasses import dataclass

@dataclass
class Config:
    ignore: Optional[re.Pattern] = re.compile("[^\S\n\r]*")
