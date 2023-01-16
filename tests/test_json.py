from structural_parser.behaviors.cast import cast
from structural_parser.examples.json import Json


def test_json():
    cast(Json, '{"a":1,"b":2}')
