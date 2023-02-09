from __future__ import annotations

import re
import string
from dataclasses import is_dataclass
from typing import Any
from typing import get_origin

import numpy as np
import rstr
from typing_inspect import get_args
from typing_inspect import is_generic_type
from typing_inspect import is_literal_type
from typing_inspect import is_tuple_type
from typing_inspect import is_union_type

from structural_parser.structures.dataclasses import METADATA_KEY
from structural_parser.utils.dotdict import dotdict
from structural_parser.utils.resolve_types import fields

# Monkey-patch rstr.xeger to reduce the number maximum number of repetitions generated from regex. This is a bit hacky,
# but sadly there doesn't seem to be any way to modify the STAR_PLUS_LIMIT module defined in rstr.xeger. (rstr.xeger
# gets overwritten in the __init__.py file, so we can't just import it and modify it.)
STAR_PLUS_LIMIT = 5


def _handle_repeat(self, start_range: int, end_range: int, value: str) -> str:
    result = []
    end_range = min((end_range, STAR_PLUS_LIMIT))
    times = self._random.randint(start_range, end_range)
    for i in range(times):
        result.append(''.join(self._handle_state(i) for i in value))
    return ''.join(result)


rstr.Xeger._handle_repeat = _handle_repeat

default_generators = {
    int  : lambda rng: rng.integers(0, 100),
    float: lambda rng: rng.random() * 100,
    str  : lambda rng: '"'
                       + "".join(rng.choice(list(string.ascii_letters), size=rng.integers(0, 5)))
                       + '"',
    bool : lambda rng: rng.choice([True, False]),
}


def generate_random_node(
    FromNode: type,
    /,
    *,
    probs: dict[type, float] = None,
    generators: dict[type, callable] = None,
    max_depth: int = 10,
    rng: np.random.Generator,
) -> Any:
    if probs is None:
        probs = {}
    if generators is None:
        generators = default_generators

    def generate_node_helper(FromNode: type, depth: int = 0) -> Any:
        if depth > max_depth:
            raise ValueError("Depth exceeded max depth")
        if FromNode in generators:
            return generators[FromNode](rng)
        if (
                is_dataclass(FromNode)
                or is_generic_type(FromNode)
                and is_dataclass(get_origin(FromNode))
        ):
            field_values = []
            for field in fields(FromNode):
                metadata = field.metadata.get(METADATA_KEY, {})
                if "matcher" in metadata:
                    field_matcher = metadata["matcher"]
                else:
                    field_matcher = field.type
                value = generate_node_helper(field_matcher, depth + 1)
                if "converter" in metadata:
                    value = metadata["converter"](value)
                field_values.append(value)
            return FromNode(*field_values)
        if is_union_type(FromNode):
            args = list(get_args(FromNode))
            # Get types for which probabilities are specified and assign them to their probabilities
            args_with_probs = {arg: probs[arg] for arg in args if arg in probs}
            # Get types for which probabilities are not specified
            args_without_probs = [arg for arg in args if arg not in probs]
            # Assign probabilities to types for which probabilities are not specified
            args_without_probs_probs = {
                arg: (1 - sum(args_with_probs.values())) / len(args_without_probs)
                for arg in args_without_probs
            }
            # Combine the two dictionaries
            args_probs = {**args_with_probs, **args_without_probs_probs}
            # Iteratively choose without replacement and try to generate a node
            while len(args_probs) > 0:
                # Choose a type
                p = np.array(list(args_probs.values()))
                p /= p.sum()
                arg = rng.choice(list(args_probs.keys()), p=p)
                # Try to generate a node
                try:
                    return generate_node_helper(arg, depth=depth + 1)
                # If we fail, remove the type from the dictionary and try again
                except ValueError:
                    del args_probs[arg]
            raise ValueError("No valid types")
        if is_tuple_type(FromNode) and Ellipsis not in get_args(FromNode):
            return tuple(
                generate_node_helper(arg, depth=depth + 1) for arg in get_args(FromNode)
            )
        if (
                is_tuple_type
                and Ellipsis in get_args(FromNode)
                or get_origin(FromNode) is list
        ):
            values = [
                generate_node_helper(get_args(FromNode)[0], depth=depth + 1)
                for _ in range(rng.integers(0, 4))
            ]
            return tuple(values) if is_tuple_type(FromNode) else values
        if is_literal_type(FromNode):
            # Choose a random value from the literal
            return rng.choice(get_args(FromNode))
        if FromNode is type(None):
            return None
        if isinstance(FromNode, re.Pattern):
            # rstr.Xeger needs a random number generator with choice and randint implementations
            # This is hacky, but it works (thanks copilot)
            xeger_rng = dotdict(choice=rng.choice, randint=rng.integers)
            return rstr.Xeger(xeger_rng).xeger(FromNode.pattern)  # type: ignore
        else:
            raise TypeError(f"Unrecognized type {FromNode}")

    return generate_node_helper(FromNode)
