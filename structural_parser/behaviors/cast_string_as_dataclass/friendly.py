from __future__ import annotations
from __future__ import annotations
from __future__ import annotations
from __future__ import annotations
from __future__ import annotations
from __future__ import annotations

import textwrap

from structural_parser.behaviors.cast_string_as_dataclass.generators.core import structural_string_cast_generator
from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import CombinatorRegistry
from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import TerminalRegistry
from structural_parser.structures.config import Config
from structural_parser.structures.result import Result
from structural_parser.structures.session import Session
from structural_parser.structures.state import State
from structural_parser.structures.string import String
from structural_parser.utils.typing import T


def cast(
    to: T,
    value: str | String,
    *,
    state: State = State(),
    config: Config = Config(),
    session: Session = None,
    allow_partial_match: bool = False
) -> Result[T]:
    """
    Casts a string to a target type using a provided configuration.

    :param to: The target type.
    :param value: The string to be cast.
    :param state: The parent state.
    :param config: The configuration to use for the casting process.
    :param allow_partial_match: Whether to allow partial matches.
    :return: The cast values.
    """
    if session is None:
        session = Session()

    string_obj = value if isinstance(value, String) else String(value)
    for result in structural_string_cast_generator(string_obj, to, state=state, config=config, session=session):
        # If the leftover string is empty, return the cast value.
        if len(result.leftover) == 0 or allow_partial_match:
            return result.value  # Otherwise, continue to the next result.

    # If no result is yielded, raise an error.

    error = ValueError(
        f"Could not cast {textwrap.shorten(str(value), width=50, placeholder='...')!r} to {textwrap.shorten(str(to), width=50, placeholder='...')!r}"
    )
    if session.longest_mismatch is not None:
        max_chars_before = 25
        max_chars_after = 50
        leftover = session.longest_mismatch.leftover
        pos = len(value) - len(leftover)
        mismatch_region_start = max(0, pos - max_chars_before)
        mismatch_region_end = min(len(value), pos + max_chars_after)
        # mismatch_region = textwrap.shorten(value[mismatch_region_start:mismatch_region_end], width=max_chars_before + max_chars_after + 3, placeholder='...')
        mismatch_region = value[mismatch_region_start:mismatch_region_end]
        # Green text for the before part, red text for the after part.
        mismatch_pos_in_region = pos - mismatch_region_start
        mismatch_region = f"\033[32m{mismatch_region[:mismatch_pos_in_region]}\033[31m{mismatch_region[mismatch_pos_in_region:]}\033[0m"
        error.add_note(f"Longest mismatch at position {pos}: '{mismatch_region}'")
        error.add_note(
            f"Expected one of: {', '.join(textwrap.shorten(str(expected), width=50, placeholder='...') for expected in session.longest_mismatch.expected)}"
        )
        error.add_note(
            f"Got: {str(session.longest_mismatch.leftover[:max_chars_after]) + '...' if len(session.longest_mismatch.leftover) > max_chars_after else ''!r}"
        )
    raise error


combinators = CombinatorRegistry()
terminals = TerminalRegistry()
