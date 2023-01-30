from __future__ import annotations

from functools import wraps
from typing import MutableMapping

from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String


def caster_cache(
    cache: MutableMapping[tuple[str | String, tuple[Combinator | Terminal, ...], int], MutableMapping[State, Result]]
):
    def decorator(f):
        @wraps(f)
        def wrapper(value: str | String, *tos: Combinator | Terminal, state: State, config: Config, session: Session):
            key1 = (value, tuple(tos), session.id)
            if key1 in cache:
                for key2, result in cache[key1].items():
                    if state.flow.consistent(key2.flow, result.flow) and state.replace(flow=None) == key2.replace(
                            flow=None
                    ):
                        result_flow = state.flow.splice(key2.flow, result.flow)
                        assert key2.flow.consistent(state.flow, result_flow)
                        assert state.flow.consistent(state.flow, result_flow)
                        final_result = result.replace(flow=result_flow)
                        # if __debug__:
                        #     expected_result = f(value, *tos, state=state, config=config, session=session)
                        #     assert final_result == expected_result
                        return final_result

            result = f(value, *tos, state=state, config=config, session=session)
            if result is not None:
                if key1 not in cache:
                    cache[key1] = {}
                cache[key1][state] = result
            return result

        return wrapper

    return decorator
