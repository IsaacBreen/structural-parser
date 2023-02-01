from __future__ import annotations

from functools import wraps
from typing import Callable
from typing import MutableMapping

from rich import print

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
    def decorator(f: Callable[..., Result]) -> Callable[..., Result]:
        @wraps(f)
        def wrapper(value: str | String, *tos: Combinator | Terminal, state: State, config: Config, session: Session):
            key1 = (value, tuple(tos), session.id)
            if key1 in cache:
                # There must be no more than one matching cached result.
                # assert (
                #     len(
                #         [
                #             (key2, result)
                #             for key2, result in cache[key1].items()
                #             if state.flow.consistent(key2.flow, result.flow) and key2 == state.replace(flow=key2.flow)
                #         ]
                #     )
                #     <= 1
                # )
                for key2, result in cache[key1].items():
                    if state.flow.consistent(key2.flow, result.flow) and key2 == state.replace(flow=key2.flow):
                        result_flow = state.flow.splice(key2.flow, result.flow)
                        assert key2.flow.consistent(state.flow, result_flow)
                        assert state.flow.consistent(state.flow, result_flow)
                        assert state.flow.is_consistent_with_being_a_past_of(result_flow)
                        final_result = result.replace(flow=result_flow)
                        if __debug__:
                            expected_result = f(value, *tos, state=state, config=config, session=session)
                            assert final_result == expected_result
                        if any(
                            [
                                # final_result.flow.history
                                # == 21009126498890018323291038806860621941465053336841813228962221903955224082008777438072052192383237950152724,
                                final_result.flow.history
                                == 82071500351704681947576858369362828835458633429865299624173739100034733636943644905823333999976863899668,
                            ]
                        ):
                            expected_result = f(value, *tos, state=state, config=config, session=session)
                            print("actual_state=\\", state)
                            print("cached_state=\\", key2)
                            print("cached_result_flow=\\", result.flow)
                            print("spliced_result_flow=\\", final_result.flow)
                            print("expected_result_flow=\\", expected_result.flow)
                            print(f"len(cache[key1])={len(cache[key1])}")
                            assert final_result == expected_result
                        final_result = final_result.replace(flow=final_result.flow.prepare_to_be_return(state.flow))
                        return final_result

            state_for_execution = state.replace(flow=state.flow.prepare_to_be_arg())
            result = f(value, *tos, state=state_for_execution, config=config, session=session)
            if result is not None:
                # if result.flow.history == 82071500351704681947576858369362828835458633429865299624173739100034733636943644905823333999976863899908:
                #     raise AssertionError
                if key1 not in cache:
                    cache[key1] = {}
                cache[key1][state_for_execution] = result
                result = result.replace(flow=result.flow.prepare_to_be_return(state.flow))
            return result

        return wrapper

    return decorator
