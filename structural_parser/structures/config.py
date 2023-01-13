import re
from typing import Optional

from structural_parser.utils.dataclasses import define


@define
class Config:
    ignore: Optional[re.Pattern] = re.compile("[^\S\n\r]*")
