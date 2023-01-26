from __future__ import annotations

from typing import Optional
from typing import Type

from immutabledict import immutabledict

from structural_parser.behaviors.cast_string_as_dataclass.generators.backtrack import persist_until_both_satisfied
from structural_parser.behaviors.cast_string_as_dataclass.generators.core import structural_string_cast_generator
from structural_parser.behaviors.cast_string_as_dataclass.special_types import RegisteredNode
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import ParseArgs
from structural_parser.structures.state import State
from structural_parser.structures.string import String


def choice_cast(
    value: str | String,
    *choices: Type[Combinator | Terminal | RegisteredNode],
    state: State,
    config: Config,
    session: Session,
) -> Optional[Result]:
    if ParseArgs(value, choices) in state.left_inject:
        result = state.left_inject[ParseArgs(value, choices)]
        assert result.choice_record == ()
        assert result.leftover_choice_instructions == ()
        return result.replace(leftover_choice_instructions=state.choice_instructions)
    if len(choices) == 0:
        return
    if ParseArgs(value, choices) in state.skip:
        return


    def state_step(state: State, result: Result) -> State:
        result_to_inject = result.replace(choice_record=(), leftover_choice_instructions=())
        return state.replace(
            left_inject=immutabledict({ParseArgs(value, choices): result_to_inject}),
            skip=state.skip[:-1],
            flow=result.flow,
        )

    def value_step(value: str | String, result: Result) -> str | String:
        return value

    def cast1(value: str | String, *, state: State) -> Optional[Result]:
        return make_choice(value, *choices, state=state, config=config, session=session)

    def cast2(value: str | String, *, state: State) -> Optional[Result]:
        return choice_cast_recursive(value, *choices, state=state, config=config, session=session)

    state_nonrecursive = state.replace(skip=(*state.skip, ParseArgs(value, choices)))

    state = state.replace(flow=state.flow.next())
    if state.flow.get() == 0:
        results = persist_until_both_satisfied(value, cast1, cast2, state=state_nonrecursive, state_step=state_step, value_step=value_step)
        if results is not None:
            result_nonrecursive, result_recursive = results
            return result_recursive
        state = state.replace(flow=state.flow.forget_subsequent().increment_current())
    assert state.flow.get() == 1
    return cast1(value, state=state_nonrecursive)


def choice_cast_recursive(
    value: str | String,
    *choices: Type[Combinator | Terminal | RegisteredNode],
    state: State,
    config: Config,
    session: Session,
) -> Optional[Result]:
    def state_step(state: State, result: Result) -> State:
        result_to_inject = result.replace(choice_record=(), leftover_choice_instructions=())
        return state.replace(
            left_inject=immutabledict({ParseArgs(value, choices): result_to_inject}),
            choice_instructions=result.leftover_choice_instructions,
            flow=result.flow,
        )

    def value_step(value: str | String, result: Result) -> str | String:
        return value

    def cast1(value: str | String, *, state: State) -> Optional[Result]:
        return make_choice(value, *choices, state=state, config=config, session=session)

    def cast2(value: str | String, *, state: State) -> Optional[Result]:
        result = choice_cast_recursive(value, *choices, state=state, config=config, session=session)
        if result is None or len(result.leftover) == len(state.left_inject[ParseArgs(value, choices)].leftover):
            # Either the cast outright failed or it didn't consume any more of the string than the non-recursive call did.
            return
        return result

    state_nonrecursive = state.replace(skip=(*state.skip, ParseArgs(value, choices)))

    if not state.flow.backtracking():
        state = state.replace(flow=state.flow.next())
    if state.flow.get() == 0:
        results = persist_until_both_satisfied(value, cast1, cast2, state=state_nonrecursive, state_step=state_step, value_step=value_step)
        if results is not None:
            result_nonrecursive, result_recursive = results
            return result_recursive
        state = state.replace(flow=state.flow.forget_subsequent().increment_current())
    assert state.flow.get() == 1
    return cast1(value, state=state_nonrecursive)


def make_choice(
    value: str | String,
    *choices: Type[Combinator | Terminal | RegisteredNode],
    state: State,
    config: Config,
    session: Session,
) -> Optional[Result]:
    state = state.replace(flow=state.flow.next())
    i = state.flow.get()
    while i < len(choices):
        result = structural_string_cast_generator(value, choices[i], state=state, config=config, session=session)
        if result is not None:
            return result
        state = state.replace(flow=state.flow.forget_subsequent().increment_current())
        assert state.flow.get() == i + 1
        i = state.flow.get()
