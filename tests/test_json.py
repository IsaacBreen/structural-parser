from structural_parser.behaviors.cast_string_as_dataclass import cast
from structural_parser.examples.json import Json, JsonObject, JsonMember, JsonString, JsonNumber, JsonArray, JsonValue, JsonBoolean, JsonNull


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
    cast(JsonArray, "[123,456]")
    cast(JsonObject, "{}")
    cast(JsonObject, '{"a":123}')
    cast(JsonObject, '{"a":123,"b":456}')
    cast(Json, '{"a":[123,456]}')
    cast(Json, '{"a":[123,456],"b":{"c":789}}')
