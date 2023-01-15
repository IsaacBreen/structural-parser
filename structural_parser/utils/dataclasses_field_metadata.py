from dataclasses import Field
from functools import singledispatch
from types import MappingProxyType
from typing import Any, Hashable


@singledispatch
def set_metadata(
    metadata_or_field: MappingProxyType | Field, /, module_key: Hashable, entry_key: Hashable, value: Any,
    overwrite: bool = False
):
    """
    Set `metadata[module_key][entry_key] = value`, where `metadata` is `metadata_or_field.metadata` if
    `metadata_or_field` is a `Field`, and `metadata_or_field` otherwise.

    :param metadata_or_field: The metadata or field to set the metadata on.
    :param module_key: The module key to use.
    :param entry_key: The entry key to use.
    :param value: The value to set.
    :param overwrite: Whether to overwrite an existing value.
    :raises KeyError: If the entry already exists and `overwrite` is False.
    """
    raise NotImplementedError(f"Dispatch not implemented for {type(metadata_or_field)}")


@set_metadata.register
def _(metadata: MappingProxyType, /, module_key: Hashable, entry_key: Hashable, value: Any, overwrite: bool = False):
    if not overwrite and entry_key in metadata.get(module_key, {}):
        raise KeyError(f"Entry {entry_key} already exists in metadata for metadata key {module_key}")
    metadata.setdefault(module_key, {})[entry_key] = value


@set_metadata.register
def _(field: Field, /, module_key: Hashable, entry_key: Hashable, value: Any, overwrite: bool = False):
    set_metadata(field.metadata, module_key, entry_key, value, overwrite=overwrite)


@singledispatch
def update_metadata(
    metadata_or_field: MappingProxyType, module_key: Hashable, overwrite: bool = False, /, **kwargs: Any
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
def _(metadata: MappingProxyType, module_key: Hashable, overwrite: bool = False, /, **kwargs: Any):
    for key, value in kwargs.items():
        set_metadata(metadata, module_key, key, value, overwrite=overwrite)


@update_metadata.register
def _(field: Field, module_key: Hashable, overwrite: bool = False, /, **kwargs: Any):
    update_metadata(field.metadata, module_key, overwrite=overwrite, **kwargs)
