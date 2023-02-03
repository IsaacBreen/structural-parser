from __future__ import annotations

from structural_parser.behaviors.cast_string_as_dataclass.generators.backtrack import Caster
from structural_parser.behaviors.cast_string_as_dataclass.generators.backtrack import Condition
from structural_parser.behaviors.cast_string_as_dataclass.generators.backtrack import persist_until_condition_met
from structural_parser.behaviors.cast_string_as_dataclass.generators.core import structural_string_cast_generator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.exceptions import InvalidFlowException
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.funcresult import err
from structural_parser.structures.funcresult import ok
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.debug.profile.hit import hits


def did_consume(value, *_, result: Result, **__) -> bool:
    return result.leftover != value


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
        if min_reps == 0:
            return ok(Result(value=(), leftover=value, flow=state.flow))

        state = state.replace(flow=state.flow.forget_subsequent().increment_current())

    if state.flow.get() == 1:
        funcresult_result = structural_string_cast_generator(
            value, to_repeat, state=state, config=config, session=session
        )
        if funcresult_result.is_ok():
            result: Result = funcresult_result.ok()
            return ok(result.replace(value=(result.value,)))

        state = state.replace(flow=state.flow.forget_subsequent().increment_current())

    if state.flow.get() == 2:
        # If the input doesn't advance then we're stuck in an infinite loop.
        assert isinstance(structural_string_cast_generator, Caster)
        assert isinstance(did_consume, Condition)
        funcresult_result_first = persist_until_condition_met(
            value,
            to_repeat,
            state=state,
            config=config,
            session=session,
            cast=structural_string_cast_generator,
            condition=did_consume,
        )

        if funcresult_result_first.is_ok():
            result_first = funcresult_result_first.ok()
            # The input has advanced, so we can get rid of the left-recursion stuff.
            state_rest = state.replace(skip=(), left_inject=None, flow=result_first.flow)

            funcresult_result_rest = repeat_cast(
                result_first.leftover, to_repeat, state=state_rest, config=config, session=session, min_reps=1
            )

            if funcresult_result_rest.is_ok():
                result_rest: Result = funcresult_result_rest.ok()
                return ok(result_rest.replace(value=(result_first.value, *result_rest.value)))

    return err(InvalidFlowException(state.flow))
