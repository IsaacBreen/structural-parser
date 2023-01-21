from __future__ import annotations

from dataclasses import Field
from typing import Protocol
from typing import runtime_checkable


@runtime_checkable
class DataclassProtocol(Protocol):
    """
    A protocol for dataclasses.
    """

    __dataclass_fields__: dict[str, Field]

    def __init__(self, *args, **kwargs):
        ...
