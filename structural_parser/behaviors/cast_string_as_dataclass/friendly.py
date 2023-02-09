from __future__ import annotations

import textwrap
from typing import Literal
from typing import Type

from immutabledict import immutabledict

from structural_parser.behaviors.cast_string_as_dataclass.convert.convert import primitivize_tree
from structural_parser.behaviors.cast_string_as_dataclass.convert.convert import unprimitivize_tree
from structural_parser.behaviors.cast_string_as_dataclass.generators.core import structural_string_cast_generator
from structural_parser.behaviors.cast_string_as_dataclass.special_types import RegisteredNode
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import Combinator
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.statefulstring import StatefulString
from structural_parser.utils.controlflowmanager import ControlFlowManager


def cast(
    to: Type[Combinator | Terminal | RegisteredNode],
    value: str | StatefulString,
    *,
    state: State = None,
    config: Config = None,
    session: Session = None,
    allow_partial_match: bool = False,
):
    if session is None:
        session = Session(string=value)

    if state is None:
        state = State(flow=ControlFlowManager())

    # Preprocess the string.
    string_obj = value if isinstance(value, StatefulString) else StatefulString(value)
    if not allow_partial_match:
        string_obj = string_obj + "\0"
        to = tuple[to, Literal["\0"]]

    # Preprocess the type into an internal representation.
    to2, mapping, alias_mapping, id_mapping = primitivize_tree(to)

    if config is None:
        config = Config(symbol_table=immutabledict(alias_mapping))

    funcresult_result = structural_string_cast_generator(string_obj, to2, state=state, config=config, session=session)

    if funcresult_result.is_ok():
        result = funcresult_result.ok()
        # Map the internal representation back to the original type.
        result_value = unprimitivize_tree(result.value, mapping)

        if not allow_partial_match and len(result.leftover) == 0:
            # The string terminator was added and consumed. Omit it from the result.
            result_value = result_value[0]
        else:
            if not allow_partial_match:
                assert result.leftover == "\0"
            # The string terminator either not added (because allow_partial_match is False) or it was added but not
            # consumed. In either case, we can return the result as-is.
            result_value = result_value

        return result_value

    # If no result was returned, raise an error.
    error = ValueError(
        f"Could not cast {textwrap.shorten(str(string_obj), width=50, placeholder='...')!r} to {textwrap.shorten(str(to), width=50, placeholder='...')!r}"
    )
    if hasattr(error, "add_note"):
        if session.longest_mismatch is None:
            error.add_note("No terminals matched at all.")
        else:
            if session.longest_mismatch.leftover == "\0":
                error.add_note("Matched the entire string except for the string terminator, which was not expected.")
            max_chars_before = 25
            max_chars_after = 50
            leftover = session.longest_mismatch.leftover
            pos = len(string_obj) - len(leftover)
            mismatch_region_start = max(0, pos - max_chars_before)
            mismatch_region_end = min(len(string_obj), pos + max_chars_after)
            mismatch_region = string_obj[mismatch_region_start:mismatch_region_end]
            # Green text for the before part, red text for the after part.
            mismatch_pos_in_region = pos - mismatch_region_start
            mismatch_region = f"\033[32m{mismatch_region[:mismatch_pos_in_region]}\033[31m{mismatch_region[mismatch_pos_in_region:]}\033[0m"
            error.add_note(f"Longest mismatch at position {pos}: '{mismatch_region}'")
            error.add_note(
                f"Expected one of: {', '.join(textwrap.shorten(str(expected), width=50, placeholder='...') for expected in session.longest_mismatch.expected)}"
            )
            error.add_note(
                f"Partial match: {str(session.longest_mismatch.leftover[:max_chars_after]) + '...' if len(session.longest_mismatch.leftover) > max_chars_after else ''!r}"
            )
            if not allow_partial_match:
                error.add_note(
                    "(Note: partial matches have not been allowed, so the strings above may include a string terminator "
                    "character that was appended to the string you passed in.)"
                )
    raise error
