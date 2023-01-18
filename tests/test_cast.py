from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
from typing import NamedTuple
from typing import Optional
from typing import Type
from typing import TypeVar

import pytest

from structural_parser.behaviors.cast import cast
from structural_parser.structures.dataclasses import resolve_types

T = TypeVar("T")


class TestCase(NamedTuple):
    cls: Type[T]
    string: str
    expected: T
    description: Optional[str] = None


def execute_test_case(test_case: TestCase[T]):
    cls = test_case.cls
    string = test_case.string
    expected = test_case.expected

    actual = cast(cls, string)
    assert actual == expected


def test_recursive_b_ba_baa_etc():
    @dataclass
    class X:
        x: tuple[X, Literal["a"]] | Literal["b"]

        def __post_init__(self):
            # Some extra validation to make sure the class is being initialized correctly
            assert isinstance(self.x, tuple) and isinstance(self.x[0], X) and self.x[1] == "a" or self.x == "b"

    def make_expected(num_a: int):
        return X(x="b") if num_a == 0 else X(x=(make_expected(num_a - 1), "a"))

    for num_a in range(10):
        case = TestCase(
            cls=X,
            string="b" + "a" * num_a,
            expected=make_expected(num_a),
            description=f"Test {num_a} 'a's",
        )
        execute_test_case(case)


def test_recursive_c_ca_cb_caa_cab_cba_cbb_etc():
    @dataclass
    class X:
        x: tuple[X, Literal["a"]] | tuple[X, Literal["b"]] | Literal["c"]

        def __post_init__(self):
            # Some extra validation to make sure the class is being initialized correctly
            assert isinstance(self.x, tuple) and isinstance(self.x[0], X) and self.x[1] in ("a", "b") or self.x == "c"

    execute_test_case(TestCase(cls=X, string="c", expected=X(x="c")))
    execute_test_case(TestCase(cls=X, string="ca", expected=X(x=(X(x="c"), "a"))))
    execute_test_case(TestCase(cls=X, string="cb", expected=X(x=(X(x="c"), "b"))))
    execute_test_case(TestCase(cls=X, string="caa", expected=X(x=(X(x=(X(x="c"), "a")), "a"))))
    execute_test_case(TestCase(cls=X, string="cab", expected=X(x=(X(x=(X(x="c"), "a")), "b"))))
    execute_test_case(TestCase(cls=X, string="cba", expected=X(x=(X(x=(X(x="c"), "b")), "a"))))
    execute_test_case(TestCase(cls=X, string="cbb", expected=X(x=(X(x=(X(x="c"), "b")), "b"))))
    execute_test_case(TestCase(cls=X, string="caaa", expected=X(x=(X(x=(X(x=(X(x="c"), "a")), "a")), "a"))))

def test_recursive_c_ca_cb_caa_cab_cba_cbb_etc_with_forward_refs():
    @dataclass
    class X:
        x: tuple[Y, Literal["a"]] | tuple[Y, Literal["b"]] | Literal["c"]

    @dataclass
    class Y:
        x: Z

    @dataclass
    class Z:
        x: X

    resolve_types(X, Y, Z, globalns=globals(), localns=locals())

    # test_cases = [
    #     TestCase(cls=X, string="c", expected=X(x="c")),
    #     TestCase(cls=X, string="ca", expected=X(x=(Y(x=Z(x=X(x="c"))), "a"))),
    #     TestCase(cls=X, string="cb", expected=X(x=(Y(x=Z(x=X(x="c"))), "b"))),
    #     TestCase(cls=X, string="caa", expected=X(x=(Y(x=Z(x=X(x=(Y(x=Z(x=X(x="c"))), "a")))), "a"))),
    #     TestCase(cls=X, string="cab", expected=X(x=(Y(x=Z(x=X(x=(Y(x=Z(x=X(x="c"))), "a")))), "b"))),
    #     TestCase(cls=X, string="cba", expected=X(x=(Y(x=Z(x=X(x=(Y(x=Z(x=X(x="c"))), "b")))), "a"))),
    #     TestCase(cls=X, string="cbb", expected=X(x=(Y(x=Z(x=X(x=(Y(x=Z(x=X(x="c"))), "b")))), "b"))),
    #     TestCase(
    #         cls=X, string="caaa", expected=X(x=(Y(x=Z(x=X(x=(Y(x=Z(x=X(x=(Y(x=Z(x=X(x="c"))), "a")))), "a")))), "a"))
    #     ),
    # ]
    # for case in test_cases:
    #     execute_test_case(case)
    execute_test_case(TestCase(cls=X, string="c", expected=X(x="c")))
    execute_test_case(TestCase(cls=X, string="ca", expected=X(x=(Y(x=Z(x=X(x="c"))), "a"))))
    execute_test_case(TestCase(cls=X, string="cb", expected=X(x=(Y(x=Z(x=X(x="c"))), "b"))))
    execute_test_case(TestCase(cls=X, string="caa", expected=X(x=(Y(x=Z(x=X(x=(Y(x=Z(x=X(x="c"))), "a")))), "a"))))
    execute_test_case(TestCase(cls=X, string="cab", expected=X(x=(Y(x=Z(x=X(x=(Y(x=Z(x=X(x="c"))), "a")))), "b"))))
    execute_test_case(TestCase(cls=X, string="cba", expected=X(x=(Y(x=Z(x=X(x=(Y(x=Z(x=X(x="c"))), "b")))), "a"))))
    execute_test_case(TestCase(cls=X, string="cbb", expected=X(x=(Y(x=Z(x=X(x=(Y(x=Z(x=X(x="c"))), "b")))), "b"))))
    execute_test_case(
        TestCase(cls=X, string="caaa", expected=X(x=(Y(x=Z(x=X(x=(Y(x=Z(x=X(x=(Y(x=Z(x=X(x="c"))), "a")))), "a")))), "a")))
    )

def test_abd_cd():
    @dataclass
    class X:
        x: tuple[tuple[Literal["a"], Literal["b"]] | Literal["c"], Literal["d"]]

    execute_test_case(TestCase(cls=X, string="cd", expected=X(("c", "d"))))
    execute_test_case(TestCase(cls=X, string="abd", expected=X((("a", "b"), "d"))))


def test_recursive_nested_choice():
    @dataclass
    class X:
        x: tuple[X | Literal["a"], Literal["b"]] | Literal["c"]

    execute_test_case(TestCase(cls=X, string="c", expected=X(x="c")))
    execute_test_case(TestCase(cls=X, string="ba", expected=X(x=(X(x="a"), "b"))))
    execute_test_case(TestCase(cls=X, string="ca", expected=X(x=(X(x="c"), "a"))))
    execute_test_case(TestCase(cls=X, string="baa", expected=X(x=(X(x=(X(x="a"), "a")), "b"))))
    execute_test_case(TestCase(cls=X, string="caa", expected=X(x=(X(x=(X(x="c"), "a")), "a"))))


def test_recursive_double():
    @dataclass
    class X:
        x: tuple[X, X, Literal["a"]] | Literal["b"]
    #
    execute_test_case(TestCase(cls=X, string="b", expected=X(x="b")))
    execute_test_case(TestCase(cls=X, string="bba", expected=X(x=(X(x="b"), X(x="b"), "a"))))
    execute_test_case(TestCase(cls=X, string="bab", expected=X(x=(X(x="b"), X(x="a"), "b"))))
    execute_test_case(TestCase(cls=X, string="baba", expected=X(x=(X(x="b"), X(x="a"), X(x="b"), "a"))))
    execute_test_case(TestCase(cls=X, string="baab", expected=X(x=(X(x="b"), X(x="a"), X(x="a"), "b"))))
    execute_test_case(TestCase(cls=X, string="baaba", expected=X(x=(X(x="b"), X(x="a"), X(x="a"), X(x="b"), "a"))))
    execute_test_case(TestCase(cls=X, string="baabaa", expected=X(x=(X(x="b"), X(x="a"), X(x="a"), X(x="b"), X(x="a"), "a"))))
    execute_test_case(TestCase(cls=X, string="baaab", expected=X(x=(X(x="b"), X(x="a"), X(x="a"), X(x="a"), "b"))))
    execute_test_case(TestCase(cls=X, string="baaaab", expected=X(x=(X(x="b"), X(x="a"), X(x="a"), X(x="a"), X(x="a"), "b"))))
    execute_test_case(TestCase(cls=X, string="baaabaaa", expected=X(x=(X(x="b"), X(x="a"), X(x="a"), X(x="a"), X(x="b"), X(x="a"), X(x="a"), X(x="a"), "a"))))


def test_recursive_with_absorbing_state():
    @dataclass
    class X:
        x: tuple[Y, Literal["a"]] | Literal["b"]

    @dataclass
    class Y:
        x: tuple[X, Literal["c"]] | tuple[Z, Literal["d"]] | Literal["e"]

    @dataclass
    class Z:
        x: tuple[Z, Literal["f"]] | Literal["g"]

    resolve_types(X, Y, Z, globalns=globals(), localns=locals())

    # execute_test_case(TestCase(cls=X, string="b", expected=X("b")))
    # with pytest.raises(ValueError):
    #     execute_test_case(TestCase(cls=X, string="bb", expected=X("b")))
    # execute_test_case(TestCase(cls=X, string="ea", expected=X((Y("e"), "a"))))
    execute_test_case(TestCase(cls=X, string="bca", expected=X((Y((X("b"), "c")), "a"))))
    with pytest.raises(ValueError):
        execute_test_case(TestCase(cls=X, string="bgda", expected=X((Y((Z("g"), "d")), "a"))))
    with pytest.raises(ValueError):
        execute_test_case(TestCase(cls=X, string="bgfda", expected=X((Y((Z((Z("g"), "f")), "d")), "a"))))
    # with pytest.raises(ValueError):
    #     execute_test_case(TestCase(cls=X, string="bgfffda", expected=X((Y((Z((Z((Z("g"), "f")), "f")), "f")), "d"))))
    execute_test_case(TestCase(cls=X, string="gda", expected=X((Y((Z("g"), "d")), "a"))))
    execute_test_case(TestCase(cls=X, string="gfda", expected=X((Y((Z((Z("g"), "f")), "d")), "a"))))
    execute_test_case(TestCase(cls=X, string="gffda", expected=X((Y((Z((Z((Z("g"), "f")), "f")), "d")), "a"))))
    execute_test_case(TestCase(cls=X, string="gfffda", expected=X((Y((Z((Z((Z((Z("g"), "f")), "f")), "f")), "d")), "a"))))
