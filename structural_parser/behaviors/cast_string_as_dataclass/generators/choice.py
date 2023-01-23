from __future__ import annotations

from typing import Optional
from typing import Type

from structural_parser.behaviors.cast_string_as_dataclass.generators.core import structural_string_cast_generator
from structural_parser.behaviors.cast_string_as_dataclass.special_types import RegisteredNode
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.exceptions import BacktrackError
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
    if state.choice_instructions and state.choice_instructions[-1] >= len(choices):
        return
    if len(choices) == 0:
        return
    if ParseArgs(value, choices) in state.skip:
        return
    if ParseArgs(value, choices) in state.left_inject:
        return state.left_inject[ParseArgs(value, choices)]
    state_nonrecursive = state.replace(skip=(*state.skip, ParseArgs(value, choices)))
    result_nonrecursive = choice_cast_naive(value, *choices, state=state_nonrecursive, config=config, session=session)
    if result_nonrecursive is None:
        return
    result_nonrecursive2 = result_nonrecursive
    while True:
        state_recursive = state.replace(
            left_inject=state.left_inject | {
                ParseArgs(value, choices): result_nonrecursive2.replace(
                    choice_record=(),
                    leftover_choice_instructions=()
                )
            },
            choice_instructions=result_nonrecursive2.leftover_choice_instructions,
        )
        result_recursive = choice_cast_recursive(value, *choices, state=state_recursive, config=config, session=session)
        if result_recursive is None and result_nonrecursive2.choice_record:
            # Try to backtrack.
            state_backtrack = state_nonrecursive.replace(
                choice_instructions=(
                    result_nonrecursive2.choice_record[0] + 1,
                    *result_nonrecursive2.choice_record[1:],
                )
            )
            result_nonrecursive2_new = choice_cast_naive(
                value,
                *choices,
                state=state_backtrack,
                config=config,
                session=session
            )
            assert result_nonrecursive2_new != result_nonrecursive2
            result_nonrecursive2 = result_nonrecursive2_new
            if result_nonrecursive2_new is None:
                return result_nonrecursive
        else:
            break

    if result_recursive is None:
        return result_nonrecursive

    # Add the choice outcome stacks, pretending that the recursive choices were made first (i.e. that the recursive
    # calls were made last - if this confuses you, remember that a choice between children is made *after* calling
    # the cast functions on those children (i.e. on the way back up the tree)).
    return result_recursive.replace(
        added_or_popped_choice=result_nonrecursive.added_or_popped_choice or result_recursive.added_or_popped_choice,
        choice_record=(*result_recursive.choice_record, *result_nonrecursive.choice_record),
    )


def choice_cast_recursive(
    value: str | String,
    *choices: Type[Combinator | Terminal | RegisteredNode],
    state: State,
    config: Config,
    session: Session,
) -> Optional[Result]:
    result = choice_cast_naive(value, *choices, state=state, config=config, session=session)
    if result is None:
        return
    if len(result.leftover) == len(state.left_inject[ParseArgs(value, choices)].leftover):
        # The recursive call didn't consume any more of the string than the non-recursive call did. Try to backtrack.
        if result.choice_record:
            state_backtrack = state.replace(
                choice_instructions=(result.choice_record[0] + 1, *result.choice_record[1:])
            )
            result_backtrack = choice_cast(value, *choices, state=state_backtrack, config=config, session=session)
            return result_backtrack
        else:
            return
    state_recursive = state.replace(
        left_inject=state.left_inject | {
            ParseArgs(value, choices): result.replace(choice_record=(), leftover_choice_instructions=())
        },
        choice_instructions=result.leftover_choice_instructions,
    )
    result_recursive = choice_cast_recursive(value, *choices, state=state_recursive, config=config, session=session)
    if result_recursive is None:
        return result
    else:
        assert result.leftover_choice_instructions == ()
        assert result_recursive.leftover_choice_instructions == ()
        # Add the choice outcome stacks, pretending, as above, that the recursive choices were made first.
        return result_recursive.replace(
            added_or_popped_choice=result.added_or_popped_choice or result_recursive.added_or_popped_choice,
            choice_record=(*result_recursive.choice_record, *result.choice_record),
        )


def choice_cast_naive(
    value: str | String,
    *choices: Type[Combinator | Terminal | RegisteredNode],
    state: State = State(),
    config: Config = Config(),
    session: Session,
) -> Optional[Result]:
    if len(state.choice_instructions) > 0:
        i = state.choice_instructions[-1]
        if i >= len(choices):
            return
        state_choice = state.replace(choice_instructions=state.choice_instructions[:-1])
        try:
            result = structural_string_cast_generator(value, choices[i], state=state_choice, config=config, session=session)
        except BacktrackError:
            if len(state.choice_instructions) == 1:
                raise
            else:
                # Something went wrong. With the exception of the last choice, the choice instructions should all
                # succeed. They're meant to get us back to where we were before the last choice, after all.
                return
        if result is None:
            if len(state.choice_instructions) == 1:
                return
            else:
                raise BacktrackError
        if result is None:
            if i == len(choices) - 1:  # The last choice failed.
                return
            # Forget about the choice instructions; they fail. Try the rest of the choices.
            state_rest = state.replace(choice_instructions=())
            result_rest = choice_cast_naive(value, *choices[i + 1 :], state=state_rest, config=config, session=session)
            if result_rest is None:
                return
            return result_rest.replace(choice_record=(*result_rest.choice_record[:-1], result_rest.choice_record[-1] + i + 1))
        if state.choice_instructions == ():  # The choice was made at the top level.
            assert result.leftover_choice_instructions == ()
        return result.replace(choice_record=(*result.choice_record, i), added_or_popped_choice=True)
    else:
        for i, choice in enumerate(choices):
            result = structural_string_cast_generator(value, choice, state=state, config=config, session=session)
            if result is not None:
                if state.choice_instructions == ():
                    assert result.leftover_choice_instructions == ()
                # Record the choice that was made.
                return result.replace(choice_record=(*result.choice_record, i), added_or_popped_choice=True)
            assert len(state.choice_instructions) == 0
