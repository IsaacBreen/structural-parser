from __future__ import annotations

from typing import Generator
from typing import Type
from typing import overload

from cachetools import cached

from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import combinators
from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import terminals
from structural_parser.behaviors.cast_string_as_dataclass.special_types import RegisteredNode
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.exceptions import MismatchException
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.cache.non_yielding_generator_cache import cache_duds
from structural_parser.utils.debug.profile.generator import profile_generator


@overload
def resolve_class(cls: Type[Combinator | Terminal]) -> Type[Combinator | Terminal]:
    ...


@overload
def resolve_class(cls: Type[RegisteredNode]) -> Type[Combinator | Terminal]:
    ...


@cached(cache={})
def resolve_class(cls: Type[RegisteredNode | Combinator | Terminal]) -> Type[Combinator | Terminal]:
    if not isinstance(cls, Combinator | Terminal):
        assert isinstance(cls, RegisteredNode)
        if cls in combinators:
            return combinators.get(cls)
        else:
            return terminals.get(cls)
    else:
        return cls


@profile_generator
def structural_string_cast_generator(
    value: str | String,
    to: Type[Combinator | Terminal | RegisteredNode],
    *,
    state: State,
    config: Config,
    session: Session
) -> Generator[Result, None, None]:
    cls_or_impl: Type[Combinator | Terminal] = resolve_class(to)
    if issubclass(cls_or_impl, Combinator):
        for result in cls_or_impl.generate_casts(
                to,
                value,
                state=state,
                config=config,
                session=session,
        ):
            for initialised_value in cls_or_impl.init(to, result.value):
                yield result.replace(value=initialised_value)
    elif issubclass(cls_or_impl, Terminal):
        if len(state.left_inject) > 0:
            # If there are left injectors,s they won't be happy if we don't use them. So, yield nothing and return.
            return
        else:
            result = cls_or_impl.generate_casts(
                to, value, state=state, config=config, session=session
            )
            if not isinstance(result, MismatchException):
                yield result
    else:
        # If no custom cast function is registered, raise an error
        raise TypeError(f"No cast function registered for type {cls_or_impl!r}")
