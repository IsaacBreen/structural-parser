from __future__ import annotations

from typing import Optional
from typing import Protocol
from typing import Type

from structural_parser.behaviors.cast_string_as_dataclass.special_types import RegisteredNode
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.debug.profile.hit import hits


class Caster(Protocol):
    def __call__(
        self,
        value: str | String,
        *tos: Type[Combinator | Terminal | RegisteredNode],
        state: State,
        config: Config,
        session: Session,
    ) -> Optional[Result]:
        ...


class StateStep(Protocol):
    def __call__(
        self,
        value: str | String,
        *tos: Type[Combinator | Terminal | RegisteredNode],
        state: State,
        config: Config,
        session: Session,
        result: Result,
    ) -> State:
        ...


class ValueStep(Protocol):
    def __call__(
        self,
        value: str | String,
        *tos: Type[Combinator | Terminal | RegisteredNode],
        state: State,
        config: Config,
        session: Session,
        result: Result,
    ) -> str | String:
        ...


def persist_until_both_satisfied(
    value: str | String,
    *tos: Type[Combinator | Terminal | RegisteredNode],
    cast1: Caster,
    cast2: Caster,
    state: State,
    config: Config,
    session: Session,
    state_step: StateStep,
    value_step: ValueStep,
    cast1_must_consume: bool = False,
) -> Optional[tuple[Result, Result]]:
    i = 0
    while True:
        result1 = cast1(value, *tos, state=state, config=config, session=session)
        if result1 is None:
            return
        if i > 0 and not result1.flow.cursor_at_end():
            raise AssertionError("Didn't get to the end of the flow while backtracking.")
        if cast1_must_consume and result1.leftover == value:
            # We must consume the input, but we didn't. Don't bother trying to cast2.
            pass
        else:
            state2 = state_step(value, *tos, state=state, config=config, session=session, result=result1)
            value2 = value_step(value, *tos, state=state, config=config, session=session, result=result1)
            result2 = cast2(value2, *tos, state=state2, config=config, session=session)
            if result2 is not None:
                return result1, result2
        if state.flow == result1.flow:
            # There's nothing to backtrack to in the first cast.
            return
        if not result1.flow.can_increment_current():
            return
        state = state.replace(flow=result1.flow.forget_subsequent().increment_current().track_to(state.flow))
        hits["backtrack"] += 1
        i += 1
