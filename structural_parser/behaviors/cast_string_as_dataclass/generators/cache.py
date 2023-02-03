from __future__ import annotations

from functools import wraps
from typing import Callable
from typing import MutableMapping

from datrie import Trie

from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.funcresult import ok
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.controlflowmanager import History
from structural_parser.utils.debug.profile.hit import hits


def caster_cache(
    cache: MutableMapping[
        tuple[str | String, tuple, tuple[Combinator | Terminal, ...], int], Trie[str, tuple[State, Result]]
    ],
    pedantic: bool = False,
):
    def decorator(f: Callable[..., FuncResult[Result, Exception]]) -> Callable[..., FuncResult[Result, Exception]]:
        @wraps(f)
        def wrapper(value: str | String, *tos: Combinator | Terminal, state: State, config: Config, session: Session):
            key1 = (value, tuple(tos), state.replace(flow=None), session.id)
            if key1 in cache:
                key2 = bin(state.flow.relative_to(state.flow.cursor).history)[2:]
                # if key2 == "0":
                #     key2 = ""
                key2 = key2.zfill(max(len(key) for key in cache[key1].keys()))
                key2 = key2[::-1]
                for state_cached, result_cached in cache[key1].prefix_values(key2):
                    if state.flow.consistent_with(state_cached.flow, result_cached.flow):
                        assert len(cache[key1].prefixes(key2)) > 0, f"{key2} should have any prefixes in {cache[key1].keys()}"
                        hits["cache hit"] += 1
                        result_flow_spliced = state.flow.splice(state_cached.flow, result_cached.flow)
                        result_flow_spliced = result_flow_spliced.remember_non_historical(state.flow)
                        result = result_cached.replace(flow=result_flow_spliced)
                        if pedantic:
                            result_expected = f(value, *tos, state=state, config=config, session=session).expect(
                                "Function call must succeed for cached result"
                            )

                            result_expected_to_compare = result_expected.replace(
                                flow=result_expected.flow.forget_subsequent().forget_non_historical()
                            )
                            result_to_compare = result.replace(
                                flow=result.flow.forget_subsequent().forget_non_historical()
                            )
                            assert result_to_compare == result_expected_to_compare
                        assert result.flow.cursor_max >= state.flow.cursor_max
                        return ok(result)
                    else:
                        assert len(cache[key1].prefixes(key2)) == 0, f"{key2} should not have any prefixes in {cache[key1].keys()}"
                        hits["cache miss"] += 1

            state_preprocessed = state.replace(flow=state.flow.forget_non_historical())
            funcresult_result = f(value, *tos, state=state_preprocessed, config=config, session=session)

            if funcresult_result.is_err():
                return funcresult_result

            result = funcresult_result.ok()
            if key1 not in cache:
                cache[key1] = Trie("01")

            assert result.flow.cursor_max >= state_preprocessed.flow.cursor_max
            if not result.flow.did_forget_subsequent:
                assert result.flow.history >= state_preprocessed.flow.history
            result_postprocessed = result.replace(flow=result.flow.remember_non_historical(state.flow))
            if state.flow.did_forget_subsequent:
                assert result_postprocessed.flow.did_forget_subsequent
            key2 = bin(state.flow.forget_subsequent(result.flow.cursor_max).relative_to(state.flow.cursor).history)[2:]
            key2 = key2.zfill(result.flow.cursor_max - state.flow.cursor)
            key2 = key2[::-1]
            cache[key1][key2] = (state_preprocessed, result)
            return ok(result_postprocessed)

        return wrapper

    return decorator
