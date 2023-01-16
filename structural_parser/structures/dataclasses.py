import dataclasses
from typing import Any
from typing import get_type_hints

from delegatefn import delegate

from structural_parser.utils.dataclasses_field_metadata import set_metadata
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
    field_ = dataclasses.field(**kwargs)
    field_ = field_ if matcher is None else set_metadata(field_, METADATA_KEY, "matcher", matcher)
    field_ = field_ if converter is None else set_metadata(field_, METADATA_KEY, "converter", converter)
    return field_


def fields(class_or_instance) -> tuple[dataclasses.Field, ...]:
    """
    Return a tuple describing the fields of this dataclass.

    Accepts a dataclass or an instance of one. Tuple elements are of type Field.

    Resolves string annotations to types, where possible.
    """
    fields_ = dataclasses.fields(class_or_instance)
    annotations = get_type_hints(class_or_instance)
    for field in fields_:
        if isinstance(field.type, str) and field.name in annotations and not isinstance(annotations[field.name], str):
            field.type = annotations[field.name]
    return fields_


def get_combinator(field: dataclasses.Field) -> Any:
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
