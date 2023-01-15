import dataclasses
from typing import Any

from delegatefn import delegate

from structural_parser.utils.singleton import singleton

METADATA_KEY, _ = singleton("METADATA_KEY")


@delegate(dataclasses.field)
def field(matcher: Any = None, converter: callable = None, **kwargs):
    """
    A wrapper around `dataclasses.field` that adds metadata to the field.

    :param matcher: The type to cast the field to.
    :param converter: The converter to use to convert the field.
    :param kwargs: The keyword arguments to pass to `dataclasses.field`.
    :return: The field.
    :raises KeyError: If the metadatum already exists and `overwrite` is False.
    """
    return dataclasses.field(**kwargs)
