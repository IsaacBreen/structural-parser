from __future__ import annotations

import re
import typing
from abc import abstractmethod
from dataclasses import Field
from dataclasses import dataclass
from dataclasses import field
from dataclasses import is_dataclass
from functools import partial
from types import NoneType
from typing import Any
from typing import Callable
from typing import Generator
from typing import List
from typing import Literal
from typing import Protocol
from typing import Type
from typing import TypeVar
from typing import TypeVarTuple
from typing import Union
from typing import _LiteralSpecialForm  # type: ignore
from typing import get_origin
from typing import runtime_checkable

from typing_inspect import is_generic_type
from typing_inspect import is_literal_type
from typing_inspect import is_tuple_type
from typing_inspect import is_union_type

from structural_parser.structures.config import Config
from structural_parser.structures.dataclasses import METADATA_KEY
from structural_parser.structures.dataclasses import fields
from structural_parser.structures.dataclasses import get_combinator
from structural_parser.structures.result import Result
from structural_parser.structures.state import ParseArgs
from structural_parser.structures.state import State

T = TypeVar("T")
U = TypeVar("U")
Ts = TypeVarTuple("Ts")


@runtime_checkable
class DataclassProtocol(Protocol):
    """
    A protocol for dataclasses.
    """

    __dataclass_fields__: dict[str, Field]


def structural_string_cast_generator(
    value: Any, to: T, *, state: State, config: Config
) -> Generator[Result[T], None, None]:
    """
    Casts a value to a target type using a provided configuration.

    :param value: The value to be cast.
    :param to: The target type.
    :param state: The parent state.
    :param config: The configuration to use for the casting process.
    :return: A generator yielding a Result containing the cast value and leftover string.
    """

    if to in combinators:
        combinator: Type[Combinator] = combinators.get(to)
        for result in combinator.generate_casts(value, *combinator.get_args(to), state=state, config=config):
            for initialised_value in combinator.init(to, result.value):
                yield result.replace(value=initialised_value)
    elif to in terminals:
        if len(state.left_inject) > 0:
            # If there are left injectors, they won't be happy if we don't use them. So, yield nothing and return.
            return
        else:
            yield from terminals.get(to).generate_casts(value, to, state=state, config=config)
    else:
        # If no custom cast function is registered, raise an error
        raise TypeError(f"No cast function registered for type {to!r}")


def cast(to: T, value: str, *, state: State = State(), config: Config = Config()) -> T:
    """
    Casts a string to a target type using a provided configuration.

    :param to: The target type.
    :param value: The string to be cast.
    :param state: The parent state.
    :param config: The configuration to use for the casting process.
    :return: The cast value.
    """

    for result in structural_string_cast_generator(value, to, state=state, config=config):
        # If the leftover string is empty, return the cast value.
        if not result.leftover or result.leftover.isspace():
            return result.value  # Otherwise, continue to the next result.

    # If no result is yielded, raise an error.
    raise ValueError(f"Could not cast {value!r} to {to!r}")


def repeat_cast(
    value: str, to_repeat: T, *, state: State = State(), config: Config = Config()
) -> Generator[Result[tuple], None, None]:
    """
    This function applies the casting process repeatedly on the input value using the provided object to repeat and configuration.

    :param value: The input string to be cast.
    :param to_repeat: The object to repeat the casting process on.
    :param state: The parent state.
    :param config: The configuration to use for the casting process.
    :return: A generator yielding a Result containing the cast value and leftover string.
    """
    for result_first in structural_string_cast_generator(value, to_repeat, state=state, config=config):
        if result_first.leftover == value:
            # If the leftover string is the same as the input string, there's no point in repeating.
            continue
        else:
            # The input has advanced, so we can get rid of the left-recursion stuff.
            state_rest = state.replace(skip=(), left_inject={})
            for result_rest in repeat_cast(result_first.leftover, to_repeat, state=state_rest, config=config):
                yield Result(value=(result_first.value, *result_rest.value), leftover=result_rest.leftover)
    yield Result(value=(), leftover=value)


def sequential_cast(
    value: str, *tos: T, state: State = State(), config: Config = Config()
) -> Generator[Result[tuple], None, None]:
    """
    This function applies the casting process sequentially on the input value using the provided objects and configuration.

    :param value: The input string to be cast.
    :param tos: The objects to cast the input to, in sequence.
    :param state: The parent state.
    :param config: The configuration to use for the casting process.
    :return: A generator yielding a Result containing the cast value and leftover string.
    """
    if not tos:
        # Return an empty tuple if no types are provided
        yield Result(value=(), leftover=value)
    else:
        for result_first in structural_string_cast_generator(value, tos[0], state=state, config=config):
            if result_first.leftover != value:
                # The input has advanced, so we can get rid of the left-recursion stuff.
                state_rest = state.replace(skip=(), left_inject={})
            else:
                state_rest = state
            for result_rest in sequential_cast(result_first.leftover, *tos[1:], state=state_rest, config=config):
                yield Result(value=(result_first.value, *result_rest.value), leftover=result_rest.leftover)


def choice_cast(
    value: str, *choices: T, state: State = State(), config: Config = Config()
) -> Generator[Result[T], None, None]:
    if ParseArgs(value, choices) in state.skip:
        return
    elif ParseArgs(value, choices) in state.left_inject:
        yield state.left_inject[ParseArgs(value, choices)]
        return
    state_nonrecursive = state.replace(skip=(*state.skip, ParseArgs(value, choices)))
    for result_nonrecursive in choice_cast_naive(value, *choices, state=state_nonrecursive, config=config):
        state_recursive = state.replace(
            left_inject=state.left_inject | {ParseArgs(value, choices): result_nonrecursive}
        )
        yield from choice_cast_recursive(value, *choices, state=state_recursive, config=config)
        yield result_nonrecursive


def choice_cast_recursive(value: str, *choices: T, state: State, config: Config) -> Generator[Result[T], None, None]:
    for result in choice_cast_naive(value, *choices, state=state, config=config):
        # If the result is the same as the injected result, we don't need to yield it (the caller will do so).
        if result.leftover == state.left_inject[ParseArgs(value, choices)].leftover:
            continue
        state_recursive = state.replace(left_inject=state.left_inject | {ParseArgs(value, choices): result})
        yield from choice_cast_recursive(value, *choices, state=state_recursive, config=config)
        yield result


def choice_cast_naive(
    value: str, *choices: T, state: State = State(), config: Config = Config()
) -> Generator[Result[T], None, None]:
    for choice in choices:
        yield from structural_string_cast_generator(value, choice, state=state, config=config)


@dataclass
class CheckerRegistry:
    """
    A registry of check functions.
    """

    checks: set[Callable[[Any], bool]] = field(default_factory=set)

    def register(self, check: Callable[[Any], bool]):
        """
        Register a check function.
        """
        self.checks.add(check)

    def __call__(self, value: Any, /) -> bool:
        """
        Check a value against all registered check functions.
        """
        return any(check(value) for check in self.checks)


@dataclass
class CallableRegistry:
    """
    A registry of functions with conditions for their applicability.
    """

    functions: list[tuple[Callable[[Any], bool], Callable[[Any, ...], ...]]] = field(default_factory=list)

    def register(self, condition: Callable[[Any], bool], function: Callable = None, /):
        """
        Register a function.
        """
        if function is None:
            return partial(self.register, condition)
        self.functions.append((condition, function))

    def __call__(self, value: Any, /, *args, **kwargs) -> Any:
        """
        Call a function with a value that satisfies its condition.
        """
        functions = iter(self.functions)
        for condition, function in functions:
            if condition(value):
                if any(condition(value) for condition, _ in functions):
                    if __debug__:
                        raise ValueError(f"Ambiguous value: {value}")
                return function(value, *args, **kwargs)
        raise ValueError(f"Unsupported value: {value}")


@runtime_checkable
class Combinator(Protocol):
    """
    A protocol for combinator types.
    """

    @abstractmethod
    def identify(value: Any, /) -> bool:
        """
        Check if a value is an instance of the combinator.
        """

    @abstractmethod
    def get_args(self: T, /) -> tuple[Combinator, ...]:
        """
        Extract a value from the combinator.
        """

    @abstractmethod
    def evolve_type(self, *args: Combinator) -> T:
        """
        Make a copy of the combinator with the given arguments.
        """

    @abstractmethod
    def init(self, args) -> Generator:
        """
        Initialize a combinator with the given arguments.
        """

    @abstractmethod
    def generate_casts(
        value: str, *tos: T, state: State = State(), config: Config = Config()
    ) -> Generator[Result[U], None, None]:
        """
        Cast a value to the combinator type.
        """


@runtime_checkable
class Terminal(Protocol):
    """
    A protocol for terminal combinators.
    """

    @abstractmethod
    def identify(self: Any) -> bool:
        """
        Identify the terminal.
        """

    @abstractmethod
    def generate_casts(
        value: str, to: T, state: State = State(), config: Config = Config()
    ) -> Generator[Result[U], None, None]:
        """
        Cast a value to the terminal type.
        """


@dataclass
class CombinatorRegistry:
    """
    A registry of combinators.
    """

    methods: list[Type[Combinator]] = field(default_factory=list)

    def register(self, combinator: Combinator):
        """
        Register a combinator.
        """
        self.methods.append(combinator)

    def get(self, combinator: Type[Combinator]) -> Type[Combinator]:
        """
        Get a combinator from the registry.
        """
        for method in self.methods:
            if method.identify(combinator):
                return method
        raise ValueError(f"Unsupported combinator: {combinator}")

    def __contains__(self, combinator: Type[Combinator]) -> bool:
        """
        Check if a combinator is in the registry.
        """
        return any(method.identify(combinator) for method in self.methods)

    def get_args(self, combinator: Combinator) -> tuple[Combinator, ...]:
        """
        Get the arguments of a combinator.
        """
        for method in self.methods:
            if method.identify(combinator):
                return method.get_args(combinator)
        raise ValueError(f"Unsupported combinator: {combinator}")

    def evolve_type(self, combinator: Combinator, *new_args: Combinator) -> Combinator:
        """
        Evolve a combinator with new arguments.
        """
        for method in self.methods:
            if method.identify(combinator):
                return method.evolve_type(combinator, *new_args)
        raise ValueError(f"Unsupported combinator: {combinator}")


@dataclass
class TerminalRegistry:
    """
    A registry of terminal.
    """

    methods: list[Type[Terminal]] = field(default_factory=list)

    def get(self, terminal: Type[Terminal]) -> Type[Terminal]:
        """
        Get a terminal from the registry.
        """
        for method in self.methods:
            if method.identify(terminal):
                return method
        raise ValueError(f"Unsupported terminal: {terminal}")

    def __contains__(self, terminal: Type[Terminal]) -> bool:
        """
        Check if a terminal is in the registry.
        """
        return any(method.identify(terminal) for method in self.methods)

    def register(self, terminal: Terminal):
        """
        Register a terminal.
        """
        self.methods.append(terminal)


combinators = CombinatorRegistry()
terminals = TerminalRegistry()


@terminals.register
class LiteralLiteral(Terminal):
    def identify(value: Any, /) -> bool:
        return is_literal_type(value) and len(typing.get_args(value)) == 1

    def generate_casts(
        value: str, to: Terminal, state: State = State(), config: Config = Config()
    ) -> Generator[Result[U], None, None]:
        if config.ignore is not None and (match := config.ignore.match(value)):
            value = value[match.end():]
        # Get the literal type's value
        literal = typing.get_args(to)[0]
        # Yield the result if the value starts with the literal
        if value.startswith(str(literal)):
            yield Result(
                value=literal, leftover=value[len(str(literal)):]
            )


@terminals.register
class RegexLiteral(Terminal):
    def identify(value: Any, /) -> bool:
        return isinstance(value, re.Pattern)

    def generate_casts(
        value: str, to: re.Pattern, state: State = State(), config: Config = Config()
    ) -> Generator[Result[U], None, None]:
        if config.ignore is not None and (match := config.ignore.match(value)):
            value = value[match.end():]
        # Yield the result if the value matches the regex
        match = to.match(value)
        if match:
            yield Result(
                value=match.group(0), leftover=value[match.end():]
            )


@combinators.register
class TupleSequence(Combinator):
    def identify(value: Any, /) -> bool:
        return is_tuple_type(value) and Ellipsis not in typing.get_args(value)

    def get_args(self: tuple[Combinator, ...], /) -> tuple[Combinator, ...]:
        return typing.get_args(self)

    def evolve_type(self, *arguments: Combinator) -> Type[tuple[Combinator, ...]]:
        return tuple[arguments]

    def init(self, arguments) -> Generator[tuple[U, ...], None, None]:
        yield tuple(arguments)

    def generate_casts(
        value: str, *tos: T, state: State = State(), config: Config = Config()
    ) -> Generator[Result[U], None, None]:
        return sequential_cast(value, *tos, state=state, config=config)


@combinators.register
class DataclassSequence(Combinator):
    T_Dataclass = TypeVar("T_Dataclass", bound=DataclassProtocol)

    def identify(cls: Type[T_Dataclass], /) -> bool:
        return is_dataclass(cls) or is_generic_type(cls) and is_dataclass(get_origin(cls))

    def get_args(cls: Type[T_Dataclass]) -> tuple[Combinator, ...]:
        return tuple(get_combinator(field) for field in fields(cls))

    def evolve_type(cls: Type[T_Dataclass], *arguments: Combinator) -> T_Dataclass:
        raise TypeError("Dataclasses cannot be evolved")

    def init(cls: Type[T_Dataclass], arguments) -> T_Dataclass:
        # Zip the arguments with the dataclass field names
        kwargs = {}
        for field, argument in zip(fields(cls), arguments):
            # Apply a converter if one is defined
            if converter := field.metadata.get(METADATA_KEY, {}).get("converter"):
                argument = converter(argument)
            kwargs[field.name] = argument
        value = cls(**kwargs)
        # If the dataclass has a validator defined, ensure it passes
        if hasattr(value, "__validator__") and not value.__validator__():
            return
        # Yield the dataclass
        yield value

    # @lru_cache_generator(maxsize=1024, keyfn=lambda value, *tos, state, config: (value, tos, state))
    def generate_casts(
        value: str, *tos: T, state: State = State(), config: Config = Config()
    ) -> Generator[Result[U], None, None]:
        return sequential_cast(value, *tos, state=state, config=config)


@combinators.register
class NoneTypeCombinator(Combinator):
    def identify(value: Any, /) -> bool:
        return value is NoneType

    def get_args(self: Type[NoneType], /) -> tuple[()]:
        return ()

    def evolve_type(self, *arguments: Combinator) -> Type[NoneType]:
        return NoneType

    def init(self, arguments):
        yield None

    def generate_casts(
        value: str, *tos: T, state: State = State(), config: Config = Config()
    ) -> Generator[Result[U], None, None]:
        yield Result(value=None, leftover=value)


@combinators.register
class LiteralChoice(Combinator):
    def identify(value: Any, /) -> bool:
        return is_literal_type(value) and len(typing.get_args(value)) > 1

    def get_args(self) -> tuple[Combinator, ...]:
        return tuple(Literal[argument] for argument in typing.get_args(self))  # type: ignore

    def evolve_type(self, *arguments: Combinator):
        return Literal[arguments]  # type: ignore

    def init(self, argument):
        yield argument

    def generate_casts(
        value: str, *tos: T, state: State = State(), config: Config = Config()
    ) -> Generator[Result[U], None, None]:
        return choice_cast(value, *tos, state=state, config=config)


@combinators.register
class UnionChoice(Combinator):
    def identify(value: Any, /) -> bool:
        return is_union_type(value)

    def get_args(self) -> tuple[Combinator, ...]:
        return typing.get_args(self)

    def evolve_type(self, *arguments: Combinator):
        return Union[arguments]

    def init(self, argument):
        yield argument

    def generate_casts(
        value: str, *tos: T, state: State = State(), config: Config = Config()
    ) -> Generator[Result[U], None, None]:
        return choice_cast(value, *tos, state=state, config=config)


@combinators.register
class TupleRepeat(Combinator):
    def identify(value: Any, /) -> bool:
        return is_tuple_type(value) and Ellipsis in typing.get_args(value)

    def get_args(self) -> tuple[Combinator]:
        return (typing.get_args(self)[0],)

    def evolve_type(self, *arguments: Combinator):
        assert len(arguments) == 1
        return tuple[arguments[0], ...]

    def init(self, arguments):
        yield tuple(arguments)

    def generate_casts(
        value: str, *tos: T, state: State = State(), config: Config = Config()
    ) -> Generator[Result[U], None, None]:
        assert len(tos) == 1
        return repeat_cast(value, *tos, state=state, config=config)


@combinators.register
class ListRepeat(Combinator):
    def identify(value: Any, /) -> bool:
        return get_origin(value) in (list, List)

    def get_args(self) -> tuple[Combinator]:
        return (typing.get_args(self)[0],)

    def evolve_type(self, *arguments: Combinator):
        assert len(arguments) == 0
        return list[arguments[0]]

    def init(self, arguments):
        yield list(arguments)

    def generate_casts(
        value: str, *tos: T, state: State = State(), config: Config = Config()
    ) -> Generator[Result[U], None, None]:
        assert len(tos) == 1
        return repeat_cast(value, *tos, state=state, config=config)


def get_args(combinator: Combinator, combinator_registry: CombinatorRegistry = combinators) -> tuple[Combinator, ...]:
    """
    Get the arguments of a combinator.

    :param combinator: The combinator to get the arguments of.
    :param combinator_registry: The registry of combinators.
    :return: The arguments of the combinator.
    """
    return combinator_registry.get_args(combinator)


def evolve_type(
    combinator: Combinator, *new_args: Combinator, combinator_registry: CombinatorRegistry = combinators
) -> Combinator:
    """
    Evolve a combinator with new arguments.

    :param combinator: The combinator to evolve.
    :param new_args: The new arguments for the combinator.
    :param combinator_registry: The registry of combinators.
    :return: The evolved combinator.
    """
    return combinator_registry.evolve_type(combinator, *new_args)
