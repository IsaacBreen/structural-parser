from __future__ import annotations

from dataclasses import is_dataclass
from typing import Any
from typing import Union

from structural_parser.utils.dataclass_protocol import DataclassProtocol
from structural_parser.utils.resolve_types import fields


def cast_dataclass_instance_as_string(obj: DataclassProtocol) -> str:
    """Cast a dataclass instance as a string."""
    return "".join(
        cast_value_as_string(getattr(obj, field.name)) for field in fields(obj)
    )


def cast_value_as_string(value: Any) -> str:
    """Cast a field as a string."""
    if is_dataclass(value):
        return cast_dataclass_instance_as_string(value)
    elif isinstance(value, (list, tuple)):
        return "".join(cast_value_as_string(item) for item in value)
    elif isinstance(value, (str, int, float, bool)):
        return str(value)
    elif value is None:
        return ""
    else:
        raise TypeError(f"Cannot parse {value} as a string.")
