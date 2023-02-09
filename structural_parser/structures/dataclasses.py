from __future__ import annotations

import dataclasses
import sys
from functools import wraps
from typing import Any

from cachetools import cached
from delegatefn import delegate

from structural_parser.utils.dataclasses_field_metadata import set_metadata
from structural_parser.utils.singleton import singleton

METADATA_KEY, _ = singleton("METADATA_KEY")


@delegate(dataclasses.field)
def field(
    matcher: Any = None, converter: callable = None, **kwargs: object
) -> dataclasses.Field:
    """
    A wrapper around `dataclasses.field` that adds metadata to the field.

    :param matcher: The type to parse the field to.
    :param converter: The converter to use to convert the field.
    :param kwargs: The keyword arguments to pass to `dataclasses.field`.
    :return: The field.
    :raises KeyError: If the metadatum already exists and `overwrite` is False.
    """
    field_ = dataclasses.field(**kwargs)
    field_ = (
        field_
        if matcher is None
        else set_metadata(field_, METADATA_KEY, "matcher", matcher)
    )
    field_ = (
        field_
        if converter is None
        else set_metadata(field_, METADATA_KEY, "converter", converter)
    )
    return field_


@cached(cache={})
def get_matcher(field: dataclasses.Field) -> Any:
    """
    Gets the matcher of a field.

    :param field: The field to get the matcher from.
    :return: The matcher.
    :raises KeyError: If the metadatum does not exist.
    """
    if "matcher" in field.metadata.get(METADATA_KEY, {}):
        return field.metadata.get(METADATA_KEY, {})["matcher"]
    else:
        return field.type


@wraps(dataclasses.dataclass)
@delegate(dataclasses.dataclass)
def dataclass(cls: type = None, /, **kwargs: object) -> type:
    """
    A wrapper around `dataclasses.dataclass` that adds metadata to the fields.

    :param cls: The class to wrap.
    :param kwargs: The keyword arguments to pass to `dataclasses.dataclass`.
    :return: The wrapped class.
    """
    if sys.version_info < (3, 10):
        kwargs.pop("slots", None)
        kwargs.pop("kw_only", None)
    return dataclasses.dataclass(cls, **kwargs)
