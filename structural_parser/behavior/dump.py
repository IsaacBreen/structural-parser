from __future__ import annotations

from dataclasses import is_dataclass
from typing import Any

from structural_parser.utils.dataclass_protocol import DataclassProtocol
from structural_parser.utils.resolve_types import fields


def dump(obj: DataclassProtocol) -> str:
    """Cast a dataclass instance as a string."""
    return "".join(
        _dump(getattr(obj, field.name)) for field in fields(obj)
    )


def _dump(value: Any) -> str:
    """Cast a field as a string."""
    if is_dataclass(value):
        return dump(value)
    elif isinstance(value, (list, tuple)):
        return "".join(_dump(item) for item in value)
    elif isinstance(value, (str, int, float, bool)):
        return str(value)
    elif value is None:
        return ""
    else:
        raise TypeError(f"Cannot parse {value} as a string.")
