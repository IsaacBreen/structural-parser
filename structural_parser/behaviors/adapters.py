from __future__ import annotations

from dataclasses import Field
from enum import EnumType
from types import NoneType, UnionType
from typing import Generator, List, Literal, Protocol, Type, TypeVar, TypeVarTuple, Union, get_args, get_origin, \
    runtime_checkable
# @formatter:off
from typing import _LiteralSpecialForm  # type: ignore

from typing_inspect import is_literal_type, is_tuple_type, is_union_type

# @formatter:on

T = TypeVar("T")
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


class IdentifyCombinatorType:
    """
    A class that identifies the type of a combinator.
    """

    @staticmethod
    def is_literal_type(type_: object) -> bool:
        """
        Checks if the type is a literal type.

        :param type_: The type to check.
        :return: True if the type is a literal type, False otherwise.
        """
        return is_literal_type(type_) and len(get_args(type_)) == 1

    @staticmethod
    def is_sequence_type(type_: object) -> bool:
        """
        Checks if the type is a sequence type.

        :param type_: The type to check.
        :return: True if the type is a sequence type, False otherwise.
        """
        return is_tuple_type(type_) and Ellipsis not in get_args(type_)

    @staticmethod
    def is_choice_type(type_: object) -> bool:
        """
        Checks if the type is a choice type.

        :param type_: The type to check.
        :return: True if the type is a choice type, False otherwise.
        """
        return any(
            (
                is_union_type(type_),
                is_literal_type(type_) and len(get_args(type_)) > 1,
            )
        )

    @staticmethod
    def is_repeat_type(type_: object) -> bool:
        """
        Checks if the type is a repeat type.

        :param type_: The type to check.
        :return: True if the type is a repeat type, False otherwise.
        """
        return any(
            (
                is_tuple_type(type_) and Ellipsis in get_args(type_),
                get_origin(type_) in (list, List),
            )
        )


class ExtractCombinatorArguments:
    """
    A class that extracts the arguments of a combinator.
    """

    @staticmethod
    def extract_literal_argument(type_: LiteralCombinator) -> int | str | bool | EnumType | NoneType:
        """
        Extracts the argument of a literal combinator.
        """
        if is_literal_type(type_):
            yield get_args(type_)[0]
        else:
            raise TypeError(f"{type_} is not a literal type.")

    @staticmethod
    def extract_sequence_arguments(type_: SequenceCombinator) -> Generator[object, None, None]:
        """
        Extracts the argument of a sequence combinator.
        """
        if is_tuple_type(type_):
            yield from get_args(type_)
        else:
            raise TypeError(f"{type_} is not a sequence type.")

    @staticmethod
    def extract_choice_arguments(type_: ChoiceCombinator) -> Generator[object, None, None]:
        """
        Extracts the argument of a choice combinator.
        """
        if is_literal_type(type_):
            yield from get_args(type_)
        elif is_union_type(type_):
            yield from get_args(type_)
        else:
            raise TypeError(f"{type_} is not a choice type.")

    @staticmethod
    def extract_repeat_argument(type_: RepeatCombinator) -> object:
        """
        Extracts the argument of a repeat combinator.
        """
        if is_tuple_type(type_):
            yield get_args(type_)[0]
        elif get_origin(type_) in (list, List):
            yield get_args(type_)[0]
        else:
            raise TypeError(f"{type_} is not a repeat type.")

    @staticmethod
    def extract_arguments(type_: CombinatorType) -> Generator[object, None, None]:
        """
        Extracts the arguments of a combinator.
        """
        if IdentifyCombinatorType.is_literal_type(type_):
            yield from ExtractCombinatorArguments.extract_literal_argument(type_)
        elif IdentifyCombinatorType.is_sequence_type(type_):
            yield from ExtractCombinatorArguments.extract_sequence_arguments(type_)
        elif IdentifyCombinatorType.is_choice_type(type_):
            yield from ExtractCombinatorArguments.extract_choice_arguments(type_)
        elif IdentifyCombinatorType.is_repeat_type(type_):
            yield from ExtractCombinatorArguments.extract_repeat_argument(type_)
        else:
            raise TypeError(f"{type_} is not a combinator type.")


class EvolveCombinator:
    """
    Creates a copy of a combinator with the given arguments.
    """

    @staticmethod
    def evolve_literal(type_: LiteralCombinator, argument: LiteralArgument) -> LiteralCombinator:
        """
        Evolves a literal combinator.
        """
        if is_literal_type(type_):
            return Literal[argument]  # type: ignore
        else:
            raise TypeError(f"{type_} is not a literal type.")

    @staticmethod
    def evolve_sequence(type_: SequenceCombinator, *arguments: Combinator) -> SequenceCombinator:
        """
        Evolves a sequence combinator.
        """
        if is_tuple_type(type_):
            return tuple[arguments]
        else:
            raise TypeError(f"{type_} is not a sequence type.")

    @staticmethod
    def evolve_choice(type_: ChoiceCombinator, *arguments: Combinator) -> ChoiceCombinator:
        """
        Evolves a choice combinator.
        """
        if is_literal_type(type_):
            return Literal[arguments]  # type: ignore
        elif is_union_type(type_):
            return Union[arguments]
        else:
            raise TypeError(f"{type_} is not a choice type.")

    @staticmethod
    def evolve_repeat(type_: RepeatCombinator, argument: Combinator) -> RepeatCombinator:
        """
        Evolves a repeat combinator.
        """
        if is_tuple_type(type_):
            return tuple[argument, ...]
        elif get_origin(type_) in (list, List):
            return list[argument]
        else:
            raise TypeError(f"{type_} is not a repeat type.")

    @staticmethod
    def evolve(type_: CombinatorType, *arguments: LiteralArgument | Combinator) -> Combinator:
        """
        Evolves a combinator.
        """
        if IdentifyCombinatorType.is_literal_type(type_):
            return EvolveCombinator.evolve_literal(type_, arguments[0])
        elif IdentifyCombinatorType.is_sequence_type(type_):
            return EvolveCombinator.evolve_sequence(type_, *arguments)
        elif IdentifyCombinatorType.is_choice_type(type_):
            return EvolveCombinator.evolve_choice(type_, *arguments)
        elif IdentifyCombinatorType.is_repeat_type(type_):
            return EvolveCombinator.evolve_repeat(type_, arguments[0])
        else:
            raise TypeError(f"{type_} is not a combinator type.")
