import dataclasses
from functools import partial
from typing import Any
from typing import Type
from typing import TypeVar
from typing import get_type_hints

from delegatefn import delegate

from structural_parser.utils.dataclasses_field_metadata import set_metadata
from structural_parser.utils.singleton import singleton

METADATA_KEY, _ = singleton("METADATA_KEY")

T = TypeVar("T")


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


def fields(class_or_instance, globalns: dict[str, Any] = None, localns: dict[str, Any] = None) -> tuple[
    dataclasses.Field, ...]:
    """
    Return a tuple describing the fields of this dataclass.

    Accepts a dataclass or an instance of one. Tuple elements are of type Field.

    Resolves string annotations to types, where possible.

    :param class_or_instance: The class or instance to get the fields from.
    :param globalns: The global namespace.
    :param localns: The local namespace.
    """
    fields_ = dataclasses.fields(class_or_instance)
    try:
        if localns is None:
            localns = {}
        localns.setdefault(class_or_instance.__name__, class_or_instance)
        annotations = get_type_hints(class_or_instance, include_extras=True, globalns=globalns, localns=localns)
    except NameError as e:
        e.add_note(
            "If you are using a string annotation, make sure the type is defined in the global or local namespace."
        )
        e.add_note(
            "You may also be able to resolve this issue by calling `resolve_types` on the class in the namespace in which it was defined."
        )
        raise e
    for field in fields_:
        if isinstance(field.type, str) and field.name in annotations and not isinstance(annotations[field.name], str):
            field.type = annotations[field.name]
            class_or_instance.__annotations__[field.name] = annotations[field.name]
    return fields_


def resolve_types(
    *cls: Type[T], globalns: dict[str, Any] = None, localns: dict[str, Any] = None
) -> Type[T] | tuple[Type[T], ...] | partial:
    """
    Resolve string annotations to types, where possible.

    :param cls: The classes to resolve the types of.
    :param globalns: The global namespace.
    :param localns: The local namespace.
    :return: The class.
    """
    if len(cls) == 0:
        return partial(resolve_types, globalns=globalns, localns=localns)
    elif len(cls) == 1:
        fields(cls[0], globalns=globalns, localns=localns)
        return cls[0]
    else:
        return tuple(resolve_types(c, globalns=globalns, localns=localns) for c in cls)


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
