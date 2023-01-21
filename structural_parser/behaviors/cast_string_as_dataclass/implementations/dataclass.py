from __future__ import annotations

from dataclasses import is_dataclass
from typing import Generator
from typing import Type
from typing import TypeVar
from typing import get_origin

from typing_inspect import is_generic_type

from structural_parser.behaviors.cast_string_as_dataclass.generators.sequential import (
    sequential_cast,
)
from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import (
    combinators,
)
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.structures.config import Config
from structural_parser.structures.dataclasses import METADATA_KEY
from structural_parser.structures.dataclasses import get_matcher
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.dataclass_protocol import DataclassProtocol
from structural_parser.utils.resolve_types import fields
from structural_parser.utils.typing import T
from structural_parser.utils.typing import U


@combinators.register
class DataclassSequence(Combinator):
    T_Dataclass = TypeVar("T_Dataclass", bound=DataclassProtocol)

    def identify(cls: Type[T_Dataclass]) -> bool:
        return (
                is_dataclass(cls) or is_generic_type(cls) and is_dataclass(get_origin(cls))
        )

    def get_args(cls: Type[T_Dataclass]) -> tuple[Combinator, ...]:
        return tuple(get_matcher(field) for field in fields(cls))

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

    # @lru_cache_generator(maxsize=1024, keyfn=lambda value, *tos, state, config, session: (value, tos, state))
    def generate_casts(
        value: str | String,
        *tos: T,
        state: State = State(),
        config: Config = Config(),
        session: Session,
    ) -> Generator[Result[U], None, None]:
        return sequential_cast(value, *tos, state=state, config=config, session=session)
