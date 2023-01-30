from __future__ import annotations

from functools import wraps
from typing import MutableMapping
from typing import Optional

from cachetools import LRUCache

from structural_parser.behaviors.cast_string_as_dataclass.generators.backtrack import persist_until_both_satisfied
from structural_parser.behaviors.cast_string_as_dataclass.generators.core import structural_string_cast_generator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import ParseArgs
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.debug.profile.hit import hits


def state_step_nonrecursive(
    value: str | String,
    *choices: Combinator | Terminal,
    state: State,
    config: Config,
    session: Session,
    result: Result,
) -> State:
    return state.replace(left_inject=(ParseArgs(value, choices), result), flow=result.flow)


def state_step_recursive(
    value: str | String,
    *choices: Combinator | Terminal,
    state: State,
    config: Config,
    session: Session,
    result: Result,
) -> State:
    return state.replace(left_inject=(ParseArgs(value, choices), result), flow=result.flow)


def value_step(
    value: str | String,
    *choices: Combinator | Terminal,
    state: State,
    config: Config,
    session: Session,
    result: Result,
) -> str | String:
    return value


def cache_caster(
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


@cache_caster(LRUCache(maxsize=256))
def choice_cast(
    value: str | String,
    *choices: Combinator | Terminal,
    state: State,
    config: Config,
    session: Session,
) -> Optional[Result]:
    if state.left_inject is not None and ParseArgs(value, choices) == state.left_inject[0]:
        return state.left_inject[1].replace(flow=state.flow)
    if len(choices) == 0:
        return
    if ParseArgs(value, choices) in state.skip:
        return

    hits["Append to skip"] += 1
    hits["Append to skip items total"] += len(state.skip) + 1
    state = state.replace(skip=(*state.skip, ParseArgs(value, choices)), flow=state.flow.next(2))

    if state.flow.get() == 0:
        hits["choice_cast calls persist_until_both_satisfied"] += 1
        results = persist_until_both_satisfied(
            value,
            *choices,
            cast1=make_choice,
            cast2=choice_cast_recursive,
            state=state,
            config=config,
            session=session,
            state_step=state_step_nonrecursive,
            value_step=value_step,
        )
        if results is not None:
            result_nonrecursive, result_recursive = results
            return result_recursive
        state = state.replace(flow=state.flow.forget_subsequent().increment_current())

    if state.flow.get() == 1:
        return make_choice(value, *choices, state=state, config=config, session=session)


def choice_cast_recursive(
    value: str | String,
    *choices: Combinator | Terminal,
    state: State,
    config: Config,
    session: Session,
) -> Optional[Result]:
    state = state.replace(flow=state.flow.next(2))

    if state.flow.get() == 0:
        hits["choice_cast_recursive calls persist_until_both_satisfied"] += 1
        results = persist_until_both_satisfied(
            value,
            *choices,
            cast1=make_choice,
            cast2=choice_cast_recursive,
            state=state,
            config=config,
            session=session,
            state_step=state_step_recursive,
            value_step=value_step,
            cast1_must_consume=True,
        )
        if results is not None:
            result_nonrecursive, result_recursive = results
            return result_recursive
        state = state.replace(flow=state.flow.forget_subsequent().increment_current())

    if state.flow.get() == 1:
        return make_choice(value, *choices, state=state, config=config, session=session)


def make_choice(
    value: str | String,
    *choices: Combinator | Terminal,
    state: State,
    config: Config,
    session: Session,
) -> Optional[Result]:
    state = state.replace(flow=state.flow.next(len(choices)))
    i = state.flow.get()
    while i < len(choices):
        result = structural_string_cast_generator(value, choices[i], state=state, config=config, session=session)
        if result is not None:
            return result
        if not state.flow.can_increment_current():
            return
        state = state.replace(flow=state.flow.forget_subsequent().increment_current())
        assert state.flow.get() == i + 1
        i = state.flow.get()
