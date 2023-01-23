from __future__ import annotations

from typing import Optional
from typing import Type

from immutabledict import immutabledict

from structural_parser.behaviors.cast_string_as_dataclass.generators.core import structural_string_cast_generator
from structural_parser.behaviors.cast_string_as_dataclass.special_types import RegisteredNode
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.debug.profile.hit import hits


def sequential_cast(
    value: str | String,
    *tos: Type[Combinator | Terminal | RegisteredNode],
    state: State = State(),
    config: Config = Config(),
    session: Session,
) -> Optional[Result]:
    if not tos:
        # Return an empty tuple if no types are provided
        return Result(value=(), leftover=value, leftover_choice_instructions=state.choice_instructions)
    else:
        result_first = structural_string_cast_generator(value, tos[0], state=state, config=config, session=session)
        if result_first is None:
            return

        # TODO: there should be another field that is runs through the parse, even consecutive sequents,
        #  and gets updated when a sequent returns as wells

        state_rest = state.replace(choice_instructions=result_first.leftover_choice_instructions)
        if result_first.leftover != value:
            # The input has advanced, so we relax the left-recursion avoidance stuff.
            state_rest = state_rest.replace(skip=(), left_inject=immutabledict())

        hits["sequential_cast calls sequential_cast"] += 1
        result_rest = sequential_cast(
            result_first.leftover,
            *tos[1:],
            state=state_rest,
            config=config,
            session=session,
        )

        if result_rest is None:
            if result_first.choice_record:
                # Backtrack and try the next choice
                state_backtrack = state.replace(
                    choice_instructions=(result_first.choice_record[0] + 1, *result_first.choice_record[1:]),
                )
                # if state_backtrack.choice_instructions == state.choice_instructions:
                #     return
                assert state_backtrack.choice_instructions != state.choice_instructions
                result_backtrack = sequential_cast(value, *tos, state=state_backtrack, config=config, session=session)
                return result_backtrack
            else:
                return
        else:
            return result_rest.replace(
                value=(result_first.value, *result_rest.value),
                added_or_popped_choice=result_first.added_or_popped_choice or result_rest.added_or_popped_choice,
                choice_record=(*result_rest.choice_record, *result_first.choice_record)
            )
