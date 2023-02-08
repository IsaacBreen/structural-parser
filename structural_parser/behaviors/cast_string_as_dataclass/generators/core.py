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
        if pedantic and isinstance(to, Terminal) and state.flow.backtracking():
            raise AssertionError(f"Terminal {to} failed while backtracking.")
        return funcresult_result

    if isinstance(to, Terminal):
        # Register a match
        session.register_match(value, funcresult_result.ok())
    if isinstance(to, Combinator):
        funcresult_result = funcresult_result.map(lambda result: result.replace(value=to.init(result.value, config=config)))
    return funcresult_result
