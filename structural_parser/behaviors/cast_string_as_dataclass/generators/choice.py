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
    state: State = State(),
    config: Config = Config(),
    session: Session,
) -> Optional[Result]:
    if ParseArgs(value, choices) in state.left_inject:
        result = state.left_inject[ParseArgs(value, choices)]
        assert result.choice_record == ()
        assert result.leftover_choice_instructions == ()
        return result.replace(leftover_choice_instructions=state.choice_instructions)
    if state.choice_instructions and state.choice_instructions[-1] >= len(choices):
        return
    if len(choices) == 0:
        return
    if ParseArgs(value, choices) in state.skip:
        return

    state_nonrecursive = state.replace(skip=(*state.skip, ParseArgs(value, choices)))

    def state_step(state: State, result: Result) -> State:
        result_to_inject = result.replace(choice_record=(), leftover_choice_instructions=())
        return state.replace(
            left_inject=immutabledict({ParseArgs(value, choices): result_to_inject}),
            skip=state.skip[:-1],
            choice_instructions=result.leftover_choice_instructions,
        )

    def value_step(value: str | String, result: Result) -> str | String:
        return value

    def cast1(value: str | String, *, state: State) -> Optional[Result]:
        return make_choice(value, *choices, state=state, config=config, session=session)

    def cast2(value: str | String, *, state: State) -> Optional[Result]:
        return choice_cast_recursive(value, *choices, state=state, config=config, session=session)

    if state.choice_instructions:
        choice_index = state.choice_instructions[-1]
        assert choice_index < 2
        choice_state = state_nonrecursive.replace(choice_instructions=state.choice_instructions[:-1])
        if choice_index == 0:
            results = persist_until_both_satisfied(
                value, cast1, cast2, state=choice_state, state_step=state_step, value_step=value_step
            )

            if results is None:
                result = cast1(value, state=choice_state.replace(choice_instructions=()))
                if result is None:
                    return
                return result.replace(choice_record=(*result.choice_record, 1))

            result_nonrecursive, result_recursive = results
            return result_recursive.replace(
                choice_record=(*result_recursive.choice_record, *result_nonrecursive.choice_record, 0),
            )
        else:
            result = cast1(value, state=choice_state)
            if result is None:
                return
            return result.replace(choice_record=(*result.choice_record, 1))

    else:
        results = persist_until_both_satisfied(
            value, cast1, cast2, state=state_nonrecursive, state_step=state_step, value_step=value_step
        )
        if results is None:
            result = cast1(value, state=state_nonrecursive)
            if result is None:
                return
            return result.replace(choice_record=(*result.choice_record, 1))

        result_nonrecursive, result_recursive = results

        return result_recursive.replace(
            choice_record=(*result_recursive.choice_record, *result_nonrecursive.choice_record, 0),
        )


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

    if state.choice_instructions:
        choice_index = state.choice_instructions[-1]
        assert choice_index < 2
        choice_state = state.replace(choice_instructions=state.choice_instructions[:-1])
        if choice_index == 0:
            results = persist_until_both_satisfied(
                value, cast1, cast2, state=choice_state, state_step=state_step, value_step=value_step
            )

            if results is None:
                result = cast1(value, state=choice_state.replace(choice_instructions=()))
                if result is None:
                    return
                return result.replace(choice_record=(*result.choice_record, 1))

            result_nonrecursive, result_recursive = results
            return result_recursive.replace(
                choice_record=(*result_recursive.choice_record, *result_nonrecursive.choice_record, 0),
            )
        else:
            result = cast1(value, state=choice_state)
            if result is None:
                return
            return result.replace(choice_record=(*result.choice_record, 1))

    else:
        results = persist_until_both_satisfied(
            value, cast1, cast2, state=state, state_step=state_step, value_step=value_step
        )
        if results is None:
            result = cast1(value, state=state)
            if result is None:
                return
            return result.replace(choice_record=(*result.choice_record, 1))

        result_nonrecursive, result_recursive = results

        return result_recursive.replace(
            choice_record=(*result_recursive.choice_record, *result_nonrecursive.choice_record, 0),
        )


def make_choice(
    value: str | String,
    *choices: Type[Combinator | Terminal | RegisteredNode],
    state: State = State(),
    config: Config = Config(),
    session: Session,
) -> Optional[Result]:
    if len(state.choice_instructions) > 0:
        i_start = state.choice_instructions[-1]
        if i_start < len(choices):
            choice = choices[i_start]
            state = state.replace(choice_instructions=state.choice_instructions[:-1])
            result = structural_string_cast_generator(value, choice, state=state, config=config, session=session)
            if result is not None:
                return result.replace(choice_record=(*result.choice_record, i_start))
        state = state.replace(choice_instructions=())
        i_start += 1
    else:
        i_start = 0
    assert len(state.choice_instructions) == 0
    for i, choice in enumerate(choices[i_start:], i_start):
        result = structural_string_cast_generator(value, choice, state=state, config=config, session=session)
        if result is not None:
            return result.replace(choice_record=(*result.choice_record, i))
