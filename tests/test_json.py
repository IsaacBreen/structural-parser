from structural_parser.behaviors.cast_dataclass_as_string import cast_dataclass_instance_as_string
from structural_parser.behaviors.cast_string_as_dataclass import cast
from structural_parser.behaviors.utils.generate_random import generate_random_node
from structural_parser.examples.json import Json
from structural_parser.examples.json import JsonArray
from structural_parser.examples.json import JsonBoolean
from structural_parser.examples.json import JsonNull
from structural_parser.examples.json import JsonNumber
from structural_parser.examples.json import JsonObject
from structural_parser.examples.json import JsonString
from structural_parser.examples.json import JsonValue



def test_json():
    cast(JsonNull, "null")
    cast(JsonNumber, "123")
    cast(JsonString, '"abc"')
    cast(JsonBoolean, "true")
    cast(JsonValue, '"abc"')
    cast(JsonValue, "123")
    cast(JsonValue, "true")
    cast(JsonValue, "null")
    cast(JsonArray, "[]")
    cast(JsonArray, "[123]")
    cast(JsonArray, "[123, 456]")
    cast(JsonArray, '[123, "abc", true, null]')
    cast(JsonObject, "{ }")
    cast(JsonObject, '{"a": 123}')
    cast(JsonObject, '{"a": 123 , "b" : 456} ')
    cast(Json, ' {"a":[123, 456]}')
    cast(Json, '{"a": [123,456], "b": {"c":789}}')


def test_json_random():
    for _ in range(100):
        node = generate_random_node(Json, max_depth=20)
        string = cast_dataclass_instance_as_string(node)
        cast_node = cast(Json, string)
        assert node == cast_node
