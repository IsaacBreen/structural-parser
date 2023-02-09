from __future__ import annotations

from dataclasses import Field
from functools import singledispatch
from types import MappingProxyType
from typing import Any
from typing import Hashable
from typing import Union


@singledispatch
def set_metadata(
    metadata_or_field,
    module_key: Hashable,
    entry_key: Hashable,
    value: Any,
    overwrite: bool = False,
) -> Union[dict, Field]:
    """
    Set `metadata[module_key][entry_key] = value`, where `metadata` is `metadata_or_field.metadata` if
    `metadata_or_field` is a `Field`, and `metadata_or_field` otherwise.

    :param metadata_or_field: The metadata or field to set the metadata on.
    :param module_key: The module key to use.
    :param entry_key: The entry key to use.
    :param value: The value to set.
    :param overwrite: Whether to overwrite an existing value.
    :return: The metadata.
    :raises KeyError: If the entry already exists and `overwrite` is False.
    """
    raise NotImplementedError(f"Dispatch not implemented for {type(metadata_or_field)}")


@set_metadata.register(MappingProxyType)
@set_metadata.register(dict)
def _(
    metadata: Union[MappingProxyType, dict],
    module_key,
    entry_key,
    value: Any,
    overwrite: bool = False,
) -> dict:
    if not overwrite and entry_key in metadata.get(module_key, {}):
        raise KeyError(
            f"Entry {entry_key} already exists in metadata for metadata key {module_key}"
        )
    metadata = dict(metadata)
    metadata.setdefault(module_key, {}).update({entry_key: value})
    return metadata


@set_metadata.register
def _(
    field: Field, module_key, entry_key, value: Any, overwrite: bool = False
) -> Field:
    field.metadata = set_metadata(
        field.metadata, module_key, entry_key, value, overwrite=overwrite
    )
    return field


@singledispatch
def update_metadata(
    metadata_or_field: MappingProxyType,
    module_key: Hashable,
    overwrite: bool = False,
    /,
    **kwargs: Any,
):
    """
    Update `metadata[module_key]` with `kwargs`, where `metadata` is `metadata_or_field.metadata` if
    `metadata_or_field` is a `Field`, and `metadata_or_field` otherwise.

    :param metadata_or_field: The metadata or field to update the metadata on.
    :param module_key: The module key to use.
    :param overwrite: Whether to overwrite an existing value.
    :param kwargs: The keyword arguments to update the metadata with.
    :raises KeyError: If the entry already exists and `overwrite` is False.
    """
    raise NotImplementedError(f"Dispatch not implemented for {type(metadata_or_field)}")


@update_metadata.register
def _(
    metadata: MappingProxyType,
    module_key: Hashable,
    overwrite: bool = False,
    /,
    **kwargs: Any,
):
    for key, value in kwargs.items():
        metadata = set_metadata(metadata, module_key, key, value, overwrite=overwrite)
    return metadata


@update_metadata.register
def _(
    field: Field, module_key: Hashable, overwrite: bool = False, /, **kwargs: Any
) -> Field:
    field.metadata = update_metadata(
        field.metadata, module_key, overwrite=overwrite, **kwargs
    )
    return field
