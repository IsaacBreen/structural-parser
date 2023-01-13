import re
from dataclasses import fields, is_dataclass
from types import NoneType
from typing import *

from typing_inspect import *

from structural_parser.structures.config import Config
from structural_parser.structures.structural_string_cast_result import StructuralStringCastResult
from structural_parser.utils.check_functions import CheckFunctions
from structural_parser.utils.dispatch import register

T = TypeVar("T")

structural_string_cast_generator_functions: dict[Callable, Callable[..., Any]] = {}


@register(structural_string_cast_generator_functions, is_literal_type)
def structural_string_cast_generator_literal(value: Any, to: type[Literal], *, config: Config) -> Generator[
    StructuralStringCastResult[str], None, None]:
    """
    Cast a string to a string Literal, yielding a StructuralStringCastResult for each possible value.
    :param value:
    :param to:
    :param config:
    :return:
    """
    if config.ignore is not None:
        value = config.ignore.sub("", value)
    args = get_args(to)
    if args is None:
        raise TypeError
    for arg in args:
        # Only string literals are supported
        if not isinstance(arg, str):
            raise TypeError
        if value.startswith(arg):
            yield StructuralStringCastResult(value=value[: len(arg)], leftover=value[len(arg):])


@register(structural_string_cast_generator_functions, is_tuple_type)
def structural_string_cast_generator_tuple(value: Any, to: type[tuple], *, config: Config) -> Generator[
    StructuralStringCastResult[tuple], None, None]:
    args = get_args(to)
    if args is None:
        raise TypeError(f"Unsupported type: {to}. Expected tuple to have arguments.")
    if Ellipsis not in args:
        def helper(value, first, *rest):
            for result_first in structural_string_cast_generator(value, first, config=config):
                if rest:
                    for result_rest in helper(result_first.leftover, *rest):
                        yield StructuralStringCastResult(
                            value=(result_first.value,) + result_rest.value, leftover=result_rest.leftover
                        )
                else:
                    yield StructuralStringCastResult(value=(result_first.value,), leftover=result_first.leftover)

        yield from helper(value, *args)
    else:
        if not len(args) == 2:
            raise TypeError(f"A variadic tuple must have exactly two arguments.")
        if args[0] is Ellipsis:
            raise TypeError(f"The first argument of a variadic tuple must not be Ellipsis.")
        arg = args[0]

        def helper(value):
            for result_first in structural_string_cast_generator(value, arg, config=config):
                for result_rest in helper(result_first.leftover):
                    yield StructuralStringCastResult(
                        value=(result_first.value,) + result_rest.value, leftover=result_rest.leftover
                    )
            yield StructuralStringCastResult(value=(), leftover=value)

        yield from helper(value)


@register(structural_string_cast_generator_functions, is_union_type)
def structural_string_cast_generator_union(value: Any, to: type[Union], *, config: Config) -> Generator[
    StructuralStringCastResult[Union], None, None]:
    args = get_args(to)
    if args is None:
        raise TypeError(f"Unsupported type: {to}. Expected Union to have arguments.")
    for arg in args:
        yield from structural_string_cast_generator(value, arg, config=config)


@register(structural_string_cast_generator_functions, CheckFunctions.equals(NoneType))
def structural_string_cast_generator_none(value: Any, to: NoneType, *, config: Config) -> Generator[
    StructuralStringCastResult[NoneType], None, None]:
    yield from StructuralStringCastResult(value=None, leftover=value)


@register(structural_string_cast_generator_functions, is_dataclass)
def structural_string_cast_generator_dataclass(value: Any, to: type, *, config: Config) -> Generator[
    StructuralStringCastResult, None, None]:
    if not is_dataclass(to):
        raise TypeError(f"Unsupported type: {to}. Expected dataclass.")
    type_hints = get_type_hints(to)
    # Make sure all fields have a type hint
    fields_without_type_hints = [field.name for field in fields(to) if field.name not in type_hints]
    if fields_without_type_hints:
        raise TypeError(f"Unsupported type: {to}. Fields {fields_without_type_hints} have no type hint.")
    # Replace type hints of fields that have "cast" metadata
    for field in fields(to):
        if "cast" in field.metadata:
            type_hints[field.name] = field.metadata["cast"]
    fields_as_tuple = tuple[*(type_hints[field.name] for field in fields(to))]
    for result in structural_string_cast_generator(value, fields_as_tuple, config=config):
        values = {field.name: value for field, value in zip(fields(to), result.value)}
        # Apply "convert" metadata
        for field in fields(to):
            if "convert" in field.metadata:
                values[field.name] = field.metadata["convert"](values[field.name])
        yield StructuralStringCastResult(value=to(**values), leftover=result.leftover)


@register(structural_string_cast_generator_functions, CheckFunctions.instanceof(re.Pattern))
def structural_string_cast_generator_regex(value: Any, to: re.Pattern, *, config: Config) -> Generator[
    StructuralStringCastResult[str], None, None]:
    if config.ignore is not None:
        value = config.ignore.sub("", value)
    match = to.match(value)
    if match:
        yield StructuralStringCastResult(value=match.group(0), leftover=value[len(match.group(0)):])


def structural_string_cast_generator(value: Any, to: T, *, config: Config) -> Generator[
    StructuralStringCastResult[T], None, None]:
    for origin_or_type_check_fn, func in structural_string_cast_generator_functions.items():
        if origin_or_type_check_fn(to):
            yield from func(value, to, config=config)
            break
    else:
        raise TypeError(f"Unsupported type: {to}")


def structural_string_cast(value: str, to: T, *, config: Config = Config()) -> T:
    for result in structural_string_cast_generator(value, to, config=config):
        if not result.leftover:
            return result.value
    raise ValueError(f"Could not cast {value} to {to}.")
