from __future__ import annotations

from typing import Optional

from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from deepdiff import DeepDiff
from structural_parser.utils.controlflowmanager import ControlFlowManager


def structural_string_cast_generator(
    value: str | String,
    to: Combinator | Terminal,
    *,
    state: State,
    config: Config,
    session: Session,
) -> Optional[Result]:
    if isinstance(to, Terminal) and state.left_inject is not None:
        # If there is left injector, they won't be happy if we don't use them. So, return nothing.
        return
    result = to.generate_casts(value, state=state, config=config, session=session)
    if result is None:
        # If we fail while backtracking along a previously successful choice path, something has gone horribly wrong.
        if isinstance(to, Terminal) and state.flow.backtracking():
            raise AssertionError(f"Combinator {to} failed while backtracking.")
        return
    if __debug__:
        if state.flow.history != result.flow.history:
            state_same_flow = state.replace(flow=state.flow.replace_history(result.flow))
            result_second_call = to.generate_casts(value, state=state_same_flow, config=config, session=session)
            result_to_compare = result.replace(flow=result.flow.forget_subsequent())
            result_second_call_to_compare = result_second_call.replace(flow=result_second_call.flow.forget_subsequent().replace(did_backtrack=result_second_call.flow.did_backtrack or result.flow.did_backtrack))
            if result_to_compare != result_second_call_to_compare:
                error = AssertionError(
                    f"Combinator returned different results when called the second time with the flow "
                    f"of the first result."
                )
                error.add_note(f"Combinator: {to}")
                error.add_note(f"First result: {result}")
                error.add_note(f"Second result: {result_second_call}")
                raise error
    if isinstance(to, Terminal):
        # Register a match
        session.register_match(value, result)
    if isinstance(to, Combinator):
        result = result.replace(value=to.init(result.value))
    assert state.flow.cursor_max <= result.flow.cursor_max
    return result
