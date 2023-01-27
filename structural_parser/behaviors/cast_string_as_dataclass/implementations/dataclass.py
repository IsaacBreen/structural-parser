from __future__ import annotations

from dataclasses import is_dataclass
from typing import Any
from typing import ClassVar
from typing import Generator
from typing import Literal
from typing import Optional
from typing import Type
from typing import get_origin

from cachetools import cached
from typing_inspect import is_generic_type

from structural_parser.behaviors.cast_string_as_dataclass.generators.sequential import sequential_cast
from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import combinators
from structural_parser.behaviors.cast_string_as_dataclass.special_types import RegisteredNode
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Impl
from structural_parser.structures.config import Config
from structural_parser.structures.dataclasses import METADATA_KEY
from structural_parser.structures.dataclasses import get_matcher
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.debug.profile.hit import hits
from structural_parser.utils.resolve_types import fields


@combinators.register
class DataclassSequence(Combinator, Impl):
    __node_behaviour__: ClassVar[Literal["sequence", "choice", "repeat"]] = "sequence"

    @staticmethod
    def __target_check__(cls: type) -> bool:
        return (
                is_dataclass(cls) or is_generic_type(cls) and is_dataclass(get_origin(cls))
        )

    @staticmethod
    @cached(cache={})
    def get_args(cls) -> tuple[Combinator, ...]:
        hits["get dataclass args"] += 1
        return tuple(get_matcher(field) for field in fields(cls))

    @staticmethod
    def evolve_type(cls, *arguments: Type[Combinator | RegisteredNode]):
        raise TypeError("Dataclasses cannot be evolved")

    @staticmethod
    def init(cls, args) -> ~Generator[Any, Any, Any]:
        # Zip the arguments with the dataclass field names
        kwargs = {}
        for field, argument in zip(fields(cls), args):
            # Apply a converter if one is defined
            if converter := field.metadata.get(METADATA_KEY, {}).get("converter"):
                argument = converter(argument)
            kwargs[field.name] = argument
        value = cls(**kwargs)
        # If the dataclass has a validator defined, ensure it passes
        if hasattr(value, "__validator__") and not value.__validator__():
            return
        # Return the dataclass
        return value

    @staticmethod
    def generate_casts(cls, value: str | String, *, state: State, config: Config, session: Session) -> Optional[Result]:
        return sequential_cast(value, *DataclassSequence.get_args(cls), state=state, config=config, session=session)
