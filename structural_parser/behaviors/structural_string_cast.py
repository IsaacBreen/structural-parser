from typing import Any, Callable, Generator, TypeVar

from structural_parser.structures.config import Config
from structural_parser.structures.structural_string_cast_result import StructuralStringCastResult

T = TypeVar("T")

structural_string_cast_generator_functions: dict[Callable, Callable[..., Any]] = {}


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
