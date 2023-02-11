from __future__ import annotations

import pathlib

import numpy as np
import pytest

from structural_parser.behavior.dump import dump
from structural_parser.behavior.parse.parse import parse
from structural_parser.behavior.utils.generate_random import generate_random_node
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
        (Json, '[{"a": "a", "a": false, "a": "a"}, {"a": "inf"}]'),
    ],
)
def test_json(Start, string):
    value = parse(Start, string)
    assert dump(value) == string


# Test failure cases
@pytest.mark.skip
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
        parse(Start, string)


@pytest.mark.parametrize("rng_seed", [[rng_seed] for rng_seed in range(100)])
def test_json_random(rng_seed):
    rng = np.random.default_rng(rng_seed)
    node = generate_random_node(Json, max_depth=20, rng=rng)
    string = dump(node)
    cast_node = parse(Json, string)
    # assert node == cast_node

json_path = pathlib.Path(__file__).parent / "data" / "json"
json_files = list(sorted(json_path.glob("*.json")))


@pytest.mark.parametrize("path", json_files, ids=[path.name for path in json_files])
def test_json_file(path):
    with open(path) as f:
        string = f.read()
    parse(Json, string, build_tree=False)
