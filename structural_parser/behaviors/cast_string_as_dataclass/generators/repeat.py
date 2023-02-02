from __future__ import annotations

from typing import Optional

from structural_parser.behaviors.cast_string_as_dataclass.generators.core import structural_string_cast_generator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.exceptions import InternalError
from structural_parser.structures.exceptions import InvalidFlowException
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.funcresult import err
from structural_parser.structures.funcresult import ok
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.debug.profile.hit import hits


def repeat_cast(
    value: str | String,
    to_repeat: Combinator | Terminal,
    *,
    state: State,
    config: Config,
    session: Session,
    min_reps: int = 0,
) -> FuncResult[Result, Exception]:
    hits["repeat_cast"] += 1

    state = state.replace(flow=state.flow.next(3))

    if state.flow.get() == 0:
        funcresult_result_first = structural_string_cast_generator(value, to_repeat, state=state, config=config, session=session)

        # If the first cast succeeded *and* the input advanced, then we can try to cast the rest. If the input didn't
        # advance then we can't cast the rest because we'd be stuck in an infinite loop.
        if funcresult_result_first.is_ok() and funcresult_result_first.ok().leftover != value:
            result_first = funcresult_result_first.ok()
            # The input has advanced, so we can get rid of the left-recursion stuff.
            state_rest = state.replace(skip=(), left_inject=None, flow=result_first.flow)

            funcresult_result_rest = repeat_cast(
                result_first.leftover, to_repeat, state=state_rest, config=config, session=session, min_reps=1
            )

            if funcresult_result_rest.is_ok():
                result_rest: Result = funcresult_result_rest.ok()
                return ok(result_rest.replace(value=(result_first.value, *result_rest.value)))

        state = state.replace(flow=state.flow.forget_subsequent().increment_current())

    if state.flow.get() == 1:
        funcresult_result = structural_string_cast_generator(value, to_repeat, state=state, config=config, session=session)
        if funcresult_result.is_ok():
            result: Result = funcresult_result.ok()
            return ok(result.replace(value=(result.value,)))

        state = state.replace(flow=state.flow.forget_subsequent().increment_current())

    if state.flow.get() == 2:
        if min_reps == 0:
            return ok(Result(value=(), leftover=value, flow=state.flow))

    return err(InvalidFlowException(state.flow))
