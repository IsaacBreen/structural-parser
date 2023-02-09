from __future__ import annotations

from structural_parser.behavior.parse.core.structures.base_classes import Combinator
from structural_parser.behavior.parse.core.structures.base_classes import Terminal
from structural_parser.behavior.parse.core.structures.other.config import Config
from structural_parser.behavior.parse.core.structures.other.result import Result
from structural_parser.behavior.parse.core.structures.other.session import Session
from structural_parser.behavior.parse.core.structures.other.state import State
from structural_parser.behavior.parse.core.structures.other.statefulstring import StatefulString
from structural_parser.structures.exceptions import MismatchException
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.funcresult import err

pedantic = False


def parse_generator(
    value: str | StatefulString,
    to: Combinator | Terminal,
    *,
    state: State,
    config: Config,
    session: Session,
) -> FuncResult[Result, Exception]:
    if to.is_terminal(config=config) and state.left_inject is not None:
        # If there is left injector, they won't be happy if we don't use them. So, return nothing.
        return err(MismatchException())

    funcresult_result = to.parse_generator(value, state=state, config=config, session=session)

    if funcresult_result.is_err():
        # If we fail while backtracking along a previously successful choice path, something has gone horribly wrong.
        if pedantic and isinstance(to, Terminal) and state.flow.backtracking():
            raise AssertionError(f"Terminal {to} failed while backtracking.")
        return funcresult_result

    if isinstance(to, Terminal):
        # Register a match
        session.register_match(value, funcresult_result.ok())
    elif isinstance(to, Combinator):
        funcresult_result = funcresult_result.map(
            lambda result: result.replace(value=to.init(result.value, config=config))
        )
    return funcresult_result
