from __future__ import annotations

import pathlib

import numpy as np
import pytest

from structural_parser.behaviors.cast_dataclass_as_string import cast_dataclass_instance_as_string
from structural_parser.behaviors.cast_string_as_dataclass import cast
from structural_parser.behaviors.utils.generate_random import generate_random_node
from structural_parser.grammars.json import Json
from structural_parser.grammars.json import JsonArray
from structural_parser.grammars.json import JsonBoolean
from structural_parser.grammars.json import JsonNull
from structural_parser.grammars.json import JsonNumber
from structural_parser.grammars.json import JsonObject
from structural_parser.grammars.json import JsonString
from structural_parser.grammars.json import JsonValue


@pytest.mark.parametrize(
    "Start, string",
    [
        (JsonNull, "null"),
        (JsonNumber, "123"),
        (JsonString, '"abc"'),
        (JsonBoolean, "true"),
        (JsonValue, '"abc"'),
        (JsonValue, "123"),
        (JsonValue, "true"),
        (JsonValue, "null"),
        (JsonArray, "[]"),
        (JsonArray, "[123]"),
        (JsonArray, "[123, 456]"),
        (JsonArray, '[123, "abc", true, null]'),
        (JsonObject, "{ }"),
        (JsonObject, '{"a": 123}'),
        (JsonObject, '{"a": 123 , "b" : 456}'),
        (Json, ' {"a":[123, 456]}'),
        (Json, '{"a": [123,456], "b": {"c":789}}'),
        (JsonNull, " null"),  # Leading space OK
    ],
)
def test_json(Start, string):
    value = cast(Start, string)
    assert cast_dataclass_instance_as_string(value) == string


# Test failure cases
@pytest.mark.parametrize(
    "Start, string",
    [
        (JsonNull, "null "),  # Trailing space
        (JsonNull, "nul"),  # Missing l
        (JsonNumber, "1.2.3"),  # Two decimal points
        (JsonNumber, "1.2e3.4"),  # Decimal point in exponent
        (JsonNumber, "01"),  # Leading zero
    ],
)
def test_json_failure(Start, string):
    with pytest.raises(ValueError):
        cast(Start, string)


@pytest.mark.parametrize("rng_seed", [[rng_seed] for rng_seed in range(100)])
def test_json_random(rng_seed):
    rng = np.random.default_rng(rng_seed)
    node = generate_random_node(Json, max_depth=20, rng=rng)
    string = cast_dataclass_instance_as_string(node)
    cast_node = cast(Json, string)
    assert node == cast_node


json_path = pathlib.Path(__file__).parent / "data" / "json"
json_files = list(sorted(json_path.glob("*.json")))
json_files = json_files[:]
json_files = [json_files[2]]


@pytest.mark.parametrize("path", json_files, ids=[path.name for path in json_files])
def test_json_file(path):
    with open(path) as f:
        string = f.read()
    value = cast(Json, string)
    # assert cast_dataclass_instance_as_string(value) == string

