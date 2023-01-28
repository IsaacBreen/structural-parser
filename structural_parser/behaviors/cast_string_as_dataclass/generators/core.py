from __future__ import annotations

from typing import Optional
from typing import Type

from structural_parser.behaviors.cast_string_as_dataclass.resolve import resolve_class
from structural_parser.behaviors.cast_string_as_dataclass.special_types import RegisteredNode
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String


def structural_string_cast_generator(
    value: str | String,
    to: Type[Combinator | Terminal | RegisteredNode],
    *,
    state: State,
    config: Config,
    session: Session,
) -> Optional[Result]:
    # cls_or_impl: Type[Combinator | Terminal] = resolve_class(to)
    if isinstance(to, Combinator):
        result = to.generate_casts(value, state=state, config=config, session=session)
        if result is None:
            return
        if __debug__:
            if state.flow.history != result.flow.history:
                state_same_flow = state.replace(flow=result.flow.track_to(state.flow))
                result_second_call = to.generate_casts(
                    value,
                    state=state_same_flow,
                    config=config,
                    session=session
                )
                if result != result_second_call:
                    raise AssertionError(
                        f"Combinator {to!r} returned different results when called the second time with the flow "
                        "of the first result."
                    )
        return result.replace(value=to.init(result.value))
    elif isinstance(to, Terminal):
        if state.left_inject is not None:
            # If there is left injector, they won't be happy if we don't use them. So, return nothing.
            return
        else:
            result = to.generate_casts(value, state=state, config=config, session=session)
            if result is None:
                # If we fail while backtracking along a previously successful choice path, something has gone horribly wrong.
                if state.flow.backtracking():
                    raise AssertionError(
                        f"Terminal returned None, but we're backtracking along a choice path."
                    )
                return
            return result
    else:
        # If no custom cast function is registered, raise an error
        raise TypeError(f"No cast function registered for type {cls_or_impl!r}")
