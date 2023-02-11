import re
from typing import Literal
from typing import Union

from structural_parser.behavior.parse.parse import parse_rust

def test_parse_core_rust_literal():
    assert parse_rust(Literal["abc"], "abc") == "abc"


def test_parse_core_rust_tuple():
    assert parse_rust(tuple[Literal["a"], Literal["b"]], "ab") == ("a", "b")


def test_parse_core_rust_repeat():
    assert parse_rust(tuple[Literal["a"], ...], "aaaaa") == ("a", "a", "a", "a", "a")

def test_parse_core_rust_choice():
    X = Union[Literal["a"], Literal["b"]]
    assert parse_rust(X, "a") == "a"
    assert parse_rust(X, "b") == "b"



def test_parse_core_rust_regex():
    assert parse_rust(re.compile(r"a"), "a") == "a"
    assert parse_rust(re.compile(r"\d+"), "123") == "123"

def test_nested_tuple():
    assert parse_rust(tuple[tuple[Literal["a"], Literal["b"]], Literal["c"]], "abc") == (("a", "b"), "c")