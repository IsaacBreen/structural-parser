from __future__ import annotations

from abc import abstractmethod
from collections import defaultdict
from collections.abc import MutableSequence, MutableSet, MutableMapping
from dataclasses import Field, dataclass, field, is_dataclass
from enum import EnumType
from functools import partial
from types import NoneType, UnionType
from typing import List, Literal, Protocol, Type, TypeVar, TypeVarTuple, Union, get_args, get_origin, \
    runtime_checkable, overload, Any, Callable, Generator
# @formatter:off
from typing import _LiteralSpecialForm  # type: ignore

from typing_inspect import is_literal_type, is_tuple_type, is_union_type
from structural_parser.behaviors.structural_string_cast import structural_string_cast_generator
from structural_parser.structures.config import Config

from structural_parser.structures.dataclasses import get_combinator, fields
from structural_parser.structures.structural_string_cast_result import StructuralStringCastResult

# @formatter:on

T = TypeVar("T")
U = TypeVar("U")
Ts = TypeVarTuple("Ts")


@runtime_checkable
class DataclassProtocol(Protocol):
    """
    A protocol for dataclasses.
    """
    __dataclass_fields__: dict[str, Field]


Combinator = TypeVar("Combinator", bound=Union['LiteralCombinator', 'SequenceCombinator', 'ChoiceCombinator'])
CombinatorType = Type[Combinator]

# The 'dummy' here is ignored by the type checker, which will be happy to say that `Literal[1]` is an
# instance of `Type[Literal['dummy']]`.
LiteralType = _LiteralSpecialForm
LiteralArgument = TypeVar("LiteralArgument", bound=int | str | float | bool | NoneType | EnumType)

# I can't find a valid type that distinguishes between a variadic tuple like `tuple[T, ...]` and a
# non-variadic tuple like `tuple[T, T]`. So I'm using `Type[tuple]` for both.
VariadicTupleType = Type[tuple]
NonVariadicTupleType = Type[tuple]

LiteralCombinator = LiteralType
SequenceCombinator = NonVariadicTupleType
ChoiceCombinator = Type[Union[*Ts]] | Type[UnionType]
RepeatCombinator = VariadicTupleType | Type[list[T]]

LiteralCombinatorType = Type[LiteralCombinator]
SequenceCombinatorType = Type[SequenceCombinator]
ChoiceCombinatorType = Type[ChoiceCombinator]
RepeatCombinatorType = Type[RepeatCombinator]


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
    def init(self, *args):
        """
        Initialize a combinator with the given arguments.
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
    def init(self, *args: U) -> T:
        """
        Initialize a terminal with the given arguments.
        """


@dataclass
class TerminalMethods:
    """
    A registry of methods for a combinator
    """
    methods: list[Combinator] = field(default_factory=list)

    def register(self, cls: Terminal, /) -> Terminal:
        """
        Register a combinator class with the required methods.
        """
        self.methods.append(cls)
        return cls


@dataclass
class CombinatorRegistry:
    """
    A registry of combinator methods.
    """
    methods: list[Combinator] = field(default_factory=list)

    def extract(self, combinator: Combinator) -> tuple[Combinator, ...]:
        """
        Get the arguments of a combinator.
        """
        for _, methods in self.methods.items():
            if methods.check(combinator):
                return methods.extract(combinator)
        raise ValueError(f"Unsupported combinator: {combinator}")

    def evolve(self, combinator: Combinator, *new_args: Combinator) -> Combinator:
        """
        Evolve a combinator with new arguments.
        """
        for _, methods in self.methods.items():
            if methods.check(combinator):
                return methods.evolve(combinator, *new_args)
        raise ValueError(f"Unsupported combinator: {combinator}")


@dataclass
class TerminalRegistry:
    """
    A registry of terminal methods.
    """
    methods: defaultdict[Any, TerminalMethods] = field(default_factory=partial(defaultdict, TerminalMethods))

    def extract(self, terminal: Terminal) -> tuple[Terminal, ...]:
        """
        Get the arguments of a terminal.
        """
        for _, methods in self.methods.items():
            if methods.check(terminal):
                return methods.extract(terminal)
        raise ValueError(f"Unsupported terminal: {terminal}")

    def evolve(self, terminal: Terminal, *new_args: Terminal) -> Terminal:
        """
        Evolve a terminal with new arguments.
        """
        for _, methods in self.methods.items():
            if methods.check(terminal):
                return methods.evolve(terminal, *new_args)
        raise ValueError(f"Unsupported terminal: {terminal}")


combinators = CombinatorRegistry()
terminals = TerminalRegistry()


@terminals.methods['literal'].register
class LiteralLiteral(Terminal):
    def identify(value: Any, /) -> bool: return is_literal_type(value) and len(get_args(value)) == 1

    def init(self, argument): return argument


@combinators.methods['sequence'].register
class TupleSequence(Combinator):
    def identify(value: Any, /) -> bool: return is_tuple_type(value) and Ellipsis not in get_args(value)

    def get_args(self: tuple[Combinator, ...], /) -> tuple[Combinator, ...]: return get_args(self)

    def evolve_type(self, *arguments: Combinator) -> Type[tuple[Combinator, ...]]: return tuple[arguments]

    def init(self, *arguments: Combinator) -> tuple[U, ...]: return tuple(arguments)


@combinators.methods['sequence'].register
class DataclassSequence(Combinator):
    T_Dataclass = TypeVar('T_Dataclass', bound=DataclassProtocol)

    def identify(cls: Type[T_Dataclass], /) -> bool: return is_dataclass(cls)

    def get_args(cls: Type[T_Dataclass]) -> tuple[Combinator, ...]:
        return tuple(get_combinator(field) for field in fields(cls))

    def evolve_type(cls: Type[T_Dataclass], *arguments: Combinator) -> T_Dataclass:
        raise TypeError("Dataclasses fields cannot be modified.")

    def init(cls: Type[T_Dataclass], *arguments: Combinator) -> T_Dataclass: return cls(*arguments)


@combinators.methods['choice'].register
class LiteralChoice(Combinator):
    def identify(value: Any, /) -> bool: return is_literal_type(value) and len(get_args(value)) > 1

    def get_args(self) -> tuple[Combinator, ...]: return get_args(self)

    def evolve_type(self, *arguments: Combinator): return Literal[arguments]  # type: ignore

    def init(self, argument): return argument


@combinators.methods['choice'].register
class UnionChoice(Combinator):
    def identify(value: Any, /) -> bool: return is_union_type(value)

    def get_args(self) -> tuple[Combinator, ...]: return get_args(self)

    def evolve_type(self, *arguments: Combinator): return Union[arguments]

    def init(self, argument): return argument



@combinators.methods['repeat'].register
class TupleRepeat(Combinator):
    def identify(value: Any, /) -> bool: return is_tuple_type(value) and Ellipsis in get_args(value)

    def get_args(self) -> Combinator: return get_args(self)[0]

    def evolve_type(self, argument: Combinator): return tuple[argument, ...]

    def init(self, *arguments): return tuple(arguments)


@combinators.methods['repeat'].register
class ListRepeat(Combinator):
    def identify(value: Any, /) -> bool: return get_origin(value) in (list, List)

    def get_args(self) -> Combinator: return get_args(self)[0]

    def evolve_type(self, argument: Combinator): return list[argument]

    def init(self, *arguments): return list(arguments)


def extract(combinator: Combinator, combinator_registry: CombinatorRegistry = combinators) -> tuple[Combinator, ...]:
    """
    Extracts the arguments of a combinator.

    :param combinator: The combinator to get the arguments from.
    :param combinator_registry: The registry of combinators.
    :return: A generator of the arguments.
    """
    return combinator_registry.extract(combinator)


def replace(combinator: Combinator,
            *new_args: Combinator,
            combinator_registry: CombinatorRegistry = combinators) -> Combinator:
    """
    Make a copy of a combinator with new arguments.

    :param combinator: The combinator to copy.
    :param new_args: The new arguments of the combinator.
    :param combinator_registry: The registry of combinators.
    :return: The evolved combinator.
    """
    return combinator_registry.evolve(combinator, *new_args)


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
