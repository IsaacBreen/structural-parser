from __future__ import annotations

from typing import Optional

from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.exceptions import BacktrackException
from structural_parser.structures.exceptions import InternalError
from structural_parser.structures.exceptions import MismatchException
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.funcresult import err
from structural_parser.structures.funcresult import ok
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String


pedantic = False

def structural_string_cast_generator(
    value: str | String,
    to: Combinator | Terminal,
    *,
    state: State,
    config: Config,
    session: Session,
) -> FuncResult[Result, Exception]:
    if isinstance(to, Terminal) and state.left_inject is not None:
        # If there is left injector, they won't be happy if we don't use them. So, return nothing.
        return err(MismatchException())
    funcresult_result = to.generate_casts(value, state=state, config=config, session=session)
    if funcresult_result.is_err():
        # If we fail while backtracking along a previously successful choice path, something has gone horribly wrong.
        if isinstance(to, Terminal) and state.flow.backtracking():
            raise AssertionError(f"Terminal {to} failed while backtracking.")
        # elif isinstance(to, Combinator) and state.flow.backtracking() and not isinstance(funcresult_result.err(), BacktrackException):
        #     to.generate_casts(value, state=state, config=config, session=session)
        #     raise InternalError(f"Combinator {to} failed while backtracking, even though it succeeded the first time.")
        return err(BacktrackException())
    result = funcresult_result.ok()
    # if pedantic:
    #     if state.flow.history != result.flow.history:
    #         state_same_flow = state.replace(flow=state.flow.replace_history(result.flow))
    #         funcresult_result_second_call = to.generate_casts(value, state=state_same_flow, config=config, session=session)
    #         if funcresult_result_second_call.is_err():
    #             error = AssertionError(
    #                 f"Combinator {to} failed while backtracking, even though it succeeded the first time."
    #             )
    #             error.add_note(f"Combinator: {to}")
    #             error.add_note(f"First result: {result}")
    #             error.add_note(f"First state flow history:   {bin(state.flow.history):>64}")
    #             error.add_note(f"Second state flow history:  {bin(state_same_flow.flow.history):>64}")
    #             error.add_note(f"First result flow history:  {bin(result.flow.history):>64}")
    #             raise error
    #         result_second_call = funcresult_result_second_call.ok()
    #         result_to_compare = result.replace(flow=result.flow.forget_subsequent())
    #         result_second_call_to_compare = result_second_call.replace(
    #             flow=result_second_call.flow.forget_subsequent().replace(
    #                 cursor_max=max(result.flow.cursor_max, result_second_call.flow.cursor_max),
    #                 did_forget_subsequent=result.flow.did_forget_subsequent or result_second_call.flow.did_forget_subsequent,
    #             )
    #         )
    #         if result_to_compare != result_second_call_to_compare:
    #             error = AssertionError(
    #                 f"Combinator returned different results when called the second time with the flow "
    #                 f"of the first result."
    #             )
    #             error.add_note(f"Combinator: {to}")
    #             error.add_note(f"First result: {result}")
    #             error.add_note(f"Second result: {result_second_call}")
    #             error.add_note(f"First state flow history:   {bin(state.flow.history):>64}")
    #             error.add_note(f"Second state flow history:  {bin(state_same_flow.flow.history):>64}")
    #             error.add_note(f"First result flow history:  {bin(result.flow.history):>64}")
    #             error.add_note(f"Second result flow history: {bin(result_second_call.flow.history):>64}")
    #             raise error

    if isinstance(to, Terminal):
        # Register a match
        session.register_match(value, result)
    if isinstance(to, Combinator):
        result = result.replace(value=to.init(result.value, config=config))
    assert result.flow.history[: (l:=min(len(result.flow.history), len(state.flow.history)))] >= state.flow.history[:l]
    # if pedantic:
    #     assert state.flow.cursor_max <= result.flow.cursor_max
    #     if state.flow.did_forget_subsequent:
    #         assert result.flow.did_forget_subsequent
    #     if not result.flow.did_forget_subsequent:
    #         assert result.flow.history >= state.flow.history
    #     assert (state.flow.forget_subsequent().history & ( ( 1 << state.flow.current_bits) - 1)) == (result.flow.backtrack_to(state.flow).forget_subsequent().history & ( ( 1 << state.flow.current_bits) - 1))
    return ok(result)
