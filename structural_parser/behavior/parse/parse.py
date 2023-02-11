from __future__ import annotations

import textwrap
from typing import Any
from typing import Literal
from typing import Type

from immutabledict import immutabledict

from structural_parser.behavior.convert.convert import primitivize_tree
from structural_parser.behavior.convert.convert import unprimitivize_tree
from structural_parser.behavior.convert.special_types import RegisteredNode
from structural_parser.behavior.parse.core.behavior.core import parse_generator
from structural_parser.behavior.parse.core.structures.base_classes import Combinator
from structural_parser.behavior.parse.core.structures.base_classes import Terminal
from structural_parser.behavior.parse.core.structures.combinator.choice import ChoiceProxy
from structural_parser.behavior.parse.core.structures.combinator.repeat import RepeatProxy
from structural_parser.behavior.parse.core.structures.combinator.sequence import SequenceProxy
from structural_parser.behavior.parse.core.structures.other.config import Config
from structural_parser.behavior.parse.core.structures.other.postponed_init import PostponedInit
from structural_parser.behavior.parse.core.structures.other.session import Session
from structural_parser.behavior.parse.core.structures.other.state import State
from structural_parser.behavior.parse.core.structures.other.statefulstring import StatefulString
from structural_parser.behavior.parse.core.structures.terminal.literal import LiteralProxy
from structural_parser.behavior.parse.core.structures.terminal.none import NoneProxy
from structural_parser.behavior.parse.core.structures.terminal.regex import RegexProxy
from structural_parser.utils.controlflowmanager import ControlFlowManager
import core_rust

def parse(
    to: Type[Combinator | Terminal | RegisteredNode],
    value: str | StatefulString,
    *,
    backend: Literal["python", "rust"] = "python",
    **kwargs: Any,
):
    if backend == "rust":
        return parse_rust(to, value, **kwargs)
    elif backend == "python":
        return parse_python(to, value, **kwargs)
    else:
        raise ValueError(f"Invalid backend {backend!r}")


def parse_python(
    to: Type[Combinator | Terminal | RegisteredNode],
    value: str | StatefulString,
    *,
    build_tree: bool = True,
):
    state = None
    config = None
    session = None
    allow_partial_match = False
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

    funcresult_result = parse_generator(string_obj, to2, state=state, config=config, session=session)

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
        f"Could not parse {textwrap.shorten(str(string_obj), width=50, placeholder='...')!r} to {textwrap.shorten(str(to), width=50, placeholder='...')!r}"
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


def parse_rust(
    to: Combinator | Type[RegisteredNode],
    value: str,
    *,
    build_tree: bool = True,
) -> Combinator:
    allow_partial_match = False

    # Preprocess the string.
    string_obj = value
    if not allow_partial_match:
        string_obj = string_obj + "\0"
        to = tuple[to, Literal["\0"]]

    # Preprocess the type into an internal representation.
    to2, mapping, alias_mapping, id_mapping = primitivize_tree(to, alias_everything=True)

    # Convert into Rust types
    def to_rust_combinator(combinator: Combinator):
        if isinstance(combinator, SequenceProxy):
            return core_rust.Sequence([arg.id for arg in combinator.args])
        elif isinstance(combinator, ChoiceProxy):
            return core_rust.Choice([arg.id for arg in combinator.args])
        elif isinstance(combinator, RepeatProxy):
            return core_rust.Repeat(combinator.args[0].id)
        elif isinstance(combinator, LiteralProxy):
            return core_rust.Literal(combinator.value_to_match)
        elif isinstance(combinator, RegexProxy):
            return core_rust.Regex(combinator.pattern.pattern)
        elif isinstance(combinator, NoneProxy):
            return core_rust.NoneProxy()
        else:
            raise NotImplementedError(f"Type {combinator} not implemented")


    # Map ids to rust types
    symbol_table = {id: to_rust_combinator(combinator) for id, combinator in id_mapping.items()}

    start_rust = to2.id

    result: core_rust.ParseResult = core_rust.parse(start_rust, string_obj, symbol_table)

    def from_rust_postponed_init(node: core_rust.PostponedInit):
        if isinstance(node, core_rust.PostponedInit):
            return PostponedInit(node.id, args=tuple(from_rust_postponed_init(arg) for arg in node.args))
        elif isinstance(node, str):
            return node
        else:
            raise NotImplementedError(f"Type {node} not implemented")

    if not build_tree:
        return result.value

    # Map the Rust representation back to the internal (Python) representation.
    result_value: PostponedInit = from_rust_postponed_init(result.value)

    # Map the internal representation back to the original type.
    result_value: Any = unprimitivize_tree(result_value, mapping)

    if not allow_partial_match and result.carried.string_match_state.index == len(string_obj):
        # The string terminator was added and consumed. Omit it from the result.
        result_value = result_value[0]
    else:
        # The string terminator either not added (because allow_partial_match is False) or it was added but not
        # consumed. In either case, we can return the result as-is.
        result_value = result_value

    return result_value
