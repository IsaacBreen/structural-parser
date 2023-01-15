from structural_parser.behaviors.structural_cast import cast
from structural_parser.examples.json import Json


def test_json():
    cast('{"a":1,"b":2}', Json)
