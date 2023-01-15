import re
from dataclasses import fields, is_dataclass, replace
from types import NoneType
from typing import Any, Callable, Generator, Literal, TypeVar, Union, get_args, get_type_hints

from typing_inspect import is_literal_type, is_tuple_type, is_union_type

from structural_parser.structures.config import Config
from structural_parser.structures.field import METADATA_KEY
from structural_parser.structures.structural_string_cast_result import StructuralStringCastResult
from structural_parser.utils.check_functions import CheckFunctions
from structural_parser.utils.dispatch import register

T = TypeVar("T")

structural_string_cast_generator_functions: dict[Callable, Callable[..., Any]] = {}


def repeat_cast(value: str, to_repeat: T, *, config: Config = Config()) -> Generator[
    StructuralStringCastResult[tuple], None, None]:
    """
    This function applies the casting process repeatedly on the input value using the provided object to repeat and configuration.

    :param value: The input string to be cast.
    :param to_repeat: The object to repeat the casting process on.
    :param config: The configuration to use for the casting process.
    :return: A generator yielding a StructuralStringCastResult containing the cast value and leftover string.
    """
    for result_first in structural_string_cast_generator(value, to_repeat, config=config):
        for result_rest in repeat_cast(result_first.leftover, to_repeat, config=config):
            yield StructuralStringCastResult(
                value=(result_first.value,) + result_rest.value, leftover=result_rest.leftover
            )
    # Return an empty tuple by default, even if no repetitions were made
    yield StructuralStringCastResult(value=(), leftover=value)


def sequential_cast(value: str, *tos: T, config: Config = Config()) -> Generator[
    StructuralStringCastResult[tuple], None, None]:
    """
    This function applies the casting process sequentially on the input value using the provided objects and configuration.

    :param value: The input string to be cast.
    :param tos: The objects to cast the input to, in sequence.
    :param config: The configuration to use for the casting process.
    :return: A generator yielding a StructuralStringCastResult containing the cast value and leftover string.
    """
    if not tos:
        # Return an empty tuple if no types are provided
        yield StructuralStringCastResult(value=(), leftover=value)
    else:
        for result_first in structural_string_cast_generator(value, tos[0], config=config):
            for result_rest in sequential_cast(result_first.leftover, *tos[1:], config=config):
                yield StructuralStringCastResult(
                    value=(result_first.value,) + result_rest.value, leftover=result_rest.leftover
                )


#
def choice_cast(value: str, *choices: T, config: Config = Config()) -> Generator[
    StructuralStringCastResult[T], None, None]:
    """
    This function applies the casting process to the input value using the provided objects and configuration, but only yields
    results that match one of the provided choices.

    :param value: The input string to be cast.
    :param choices: The objects to cast the input to.
    :param config: The configuration to use for the casting process.
    :return: A generator yielding a StructuralStringCastResult containing the cast value and leftover string.
    """
    # Yield the results of casting value to each of the choices in turn
    for choice in choices:
        yield from structural_string_cast_generator(value, choice, config=config)


@register(structural_string_cast_generator_functions, is_literal_type)
def structural_string_cast_generator_literal(value: Any, to: type[Literal], *, config: Config) -> Generator[
    StructuralStringCastResult[str], None, None]:
    """
    This function attempts to cast a string to a specific type of string literal,
    yielding a StructuralStringCastResult for each possible value.

    :param value: The string that is to be cast to a string literal.
    :param to: The specific type of string literal to cast the value to.
    :param config: Additional configuration settings for the function.
    :return: A generator that yields StructuralStringCastResult objects for each possible match.
    """

    # Remove any substrings that match the "ignore" field in the config object
    value = config.ignore.sub("", value) if config.ignore is not None else value

    # Get the possible values for the string literal type represented by the "to" argument
    possible_values = get_args(to)

    # Raise an error if the "to" argument is not a valid string literal type
    if not possible_values:
        raise TypeError("Invalid string literal type provided.")

    # Loop through the possible values and check if value starts with them
    for arg in possible_values:
        if not isinstance(arg, str):
            raise TypeError("Invalid value in string literal type.")
        if value.startswith(arg):
            yield StructuralStringCastResult(value=arg, leftover=value[len(arg):])


@register(structural_string_cast_generator_functions, is_tuple_type)
def structural_string_cast_generator_tuple(value: Any, to: type[tuple], *, config: Config) -> Generator[
    StructuralStringCastResult[tuple], None, None]:
    """
    This function casts a value to a tuple type using a provided configuration.

    :param value: The value to be cast.
    :param to: The target tuple type.
    :param config: The configuration to use for the casting process.
    :return: A generator yielding a StructuralStringCastResult containing the cast value and leftover string.
    :raises TypeError: If the target type is not a tuple or if the special object Ellipsis is present in the tuple arguments in an invalid way.
    """
    args = get_args(to)
    if args is None:
        raise TypeError("The target type must be a tuple.")
    if Ellipsis not in args:
        generator = sequential_cast(value, *args, config=config)
    else:
        if not len(args) == 2:
            raise TypeError("Ellipsis can only be used in tuple types with exactly two arguments.")
        if args[0] is Ellipsis:
            raise TypeError("Ellipsis cannot be the first argument in the tuple.")
        generator = repeat_cast(value, args[0], config=config)
    for result in generator:
        # Replace the result with the tuple version of the value
        yield replace(result, value=tuple(result.value))


@register(structural_string_cast_generator_functions, is_union_type)
def structural_string_cast_generator_union(value: Any, to: type[Union], *, config: Config) -> Generator[
    StructuralStringCastResult[Union], None, None]:
    """
    Casts a value to a Union type using a provided configuration.

    :param value: The value to be cast.
    :param to: The target Union type.
    :param config: The configuration to use for the casting process.
    :return: A generator yielding a StructuralStringCastResult containing the cast value and leftover string.
    :raises TypeError: If no target Union types are provided.
    """

    args = get_args(to)

    # Check that union types are provided
    if not args:
        raise TypeError("Union type must have arguments.")

    yield from choice_cast(value, *args, config=config)


@register(structural_string_cast_generator_functions, CheckFunctions.equals(NoneType))
def structural_string_cast_generator_none(value: Any, to: NoneType, *, config: Config) -> Generator[
    StructuralStringCastResult[NoneType], None, None]:
    """
    Casts a value to ``None``. Generates a value of ``None`` without consuming any of the input string.

    :param value: The value to be cast.
    :param to: The target type, which must be ``None``.
    :param config: The configuration to use for the casting process.
    :return: A generator yielding a StructuralStringCastResult containing ``None`` and the input string.
    """
    yield from StructuralStringCastResult(value=None, leftover=value)


@register(structural_string_cast_generator_functions, is_dataclass)
def structural_string_cast_generator_dataclass(value: Any, to: type, *, config: Config) -> Generator[
    StructuralStringCastResult, None, None]:
    """
    Casts a value to a dataclass type, using the type hints of the dataclass fields in order as the target types.

    :param value: The value to be cast.
    :param to: The target dataclass type.
    :param config: The configuration to use for the casting process.
    :return: A generator yielding a StructuralStringCastResult containing the cast value and leftover string.
    """
    if not is_dataclass(to):
        raise TypeError("The target type must be a dataclass.")
    type_hints = get_type_hints(to)
    # Make sure all fields have a type hint
    fields_without_type_hints = [field.name for field in fields(to) if field.name not in type_hints]
    if fields_without_type_hints:
        raise TypeError(f"Dataclass {to.__name__} has fields without type hints: {fields_without_type_hints}")
    # Replace type hints of fields that have matcher metadata
    for field in fields(to):
        type_hints[field.name] = field.metadata.get(METADATA_KEY, {}).get("matcher", type_hints[field.name])
    # Construct a tuple of the target types
    fields_as_tuple = tuple[*(type_hints[field.name] for field in fields(to))]
    for result in structural_string_cast_generator(value, fields_as_tuple, config=config):
        values = {field.name: value for field, value in zip(fields(to), result.value)}
        # Apply converters to the values
        for field in fields(to):
            converter = field.metadata.get(METADATA_KEY, {}).get("converter")
            if converter is not None:
                values[field.name] = converter(values[field.name])
        # Construct the dataclass and yield the result
        yield replace(result, value=to(**values))


@register(structural_string_cast_generator_functions, CheckFunctions.instanceof(re.Pattern))
def structural_string_cast_generator_regex(value: Any, to: re.Pattern, *, config: Config) -> Generator[
    StructuralStringCastResult[str], None, None]:
    """
    Casts a value to a regex pattern, using the regex pattern to match the input string.

    :param value: The value to be cast.
    :param to: The target regex pattern.
    :param config: The configuration to use for the casting process.
    :return: A generator yielding a StructuralStringCastResult containing the matched string and leftover string.
    """

    # Remove any substrings that match the "ignore" field in the config object
    if config.ignore is not None:
        value = config.ignore.sub("", value)

    # Match the input string to the regex pattern
    match = to.match(value)

    # If the regex pattern matches, yield the result
    if match:
        yield StructuralStringCastResult(value=match.group(0), leftover=value[len(match.group(0)):])


def structural_string_cast_generator(value: Any, to: T, *, config: Config) -> Generator[
    StructuralStringCastResult[T], None, None]:
    """
    Casts a value to a target type using a provided configuration.

    :param value: The value to be cast.
    :param to: The target type.
    :param config: The configuration to use for the casting process.
    :return: A generator yielding a StructuralStringCastResult containing the cast value and leftover string.
    """

    if __debug__:
        # Ensure that there is no more than one function registered for the target type
        if sum(check_fn(to) for check_fn in structural_string_cast_generator_functions) > 1:
            raise TypeError(f"Multiple functions registered for type {to}")

    # Check if a custom cast function is registered for the target type
    for check_fn, func in structural_string_cast_generator_functions.items():
        if check_fn(to):
            # Yield the results of the custom cast function
            yield from func(value, to, config=config)
            break
    else:
        # If no custom cast function is registered, raise an error
        raise TypeError(f"No cast function registered for type {to}")


def structural_string_cast(value: str, to: T, *, config: Config = Config()) -> T:
    """
    Casts a string to a target type using a provided configuration.

    :param value: The string to be cast.
    :param to: The target type.
    :param config: The configuration to use for the casting process.
    :return: The cast value.
    """

    for result in structural_string_cast_generator(value, to, config=config):
        # If the leftover string is empty, return the cast value.
        if not result.leftover:
            return result.value
        # Otherwise, continue to the next result.

    # If no result is yielded, raise an error.
    raise ValueError(f"Could not cast {value} to {to}")
