from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import Literal
from typing import NamedTuple
from typing import Optional
from typing import Type
from typing import Union

import pytest

from structural_parser.behavior.parse.parse import parse
from structural_parser.useful.separated_list import SepList
from structural_parser.utils.resolve_types import resolve_types
from structural_parser.utils.typing import T

sys.setrecursionlimit(10000)


class TestCase(NamedTuple):
    cls: Type[T]
    string: str
    expected: T
    description: Optional[str] = None


def execute_test_case(test_case: TestCase[T]):
    cls = test_case.cls
    string = test_case.string
    expected = test_case.expected

    actual = parse(cls, string)
    assert actual == expected


def test_literal():
    X = Literal["a"]

    case = TestCase(cls=X, string="a", expected="a")
    execute_test_case(case)


def test_regex():
    X = Literal["a"]

    case = TestCase(cls=X, string="a", expected="a")
    execute_test_case(case)


def test_variadic_literal():
    X = Literal["a", "b"]

    cases = [
        TestCase(cls=X, string="b", expected="b"),
        TestCase(cls=X, string="a", expected="a"),
    ]
    for case in cases:
        execute_test_case(case)


def test_union():
    X = Union[Literal["a"], Literal["b"]]

    cases = [
        TestCase(cls=X, string="a", expected="a"),
        TestCase(cls=X, string="b", expected="b"),
    ]
    for case in cases:
        execute_test_case(case)


def test_tuple_without_ellipsis():
    X = tuple[Literal["a"], Literal["b"]]

    case = TestCase(cls=X, string="ab", expected=("a", "b"))
    execute_test_case(case)


def test_tuple_with_ellipsis():
    X = tuple[Literal["a"], ...]

    cases = [TestCase(cls=X, string="a" * i, expected=("a",) * i) for i in range(10)]
    for case in cases:
        execute_test_case(case)


X = list[Literal["a"]]


@pytest.mark.parametrize("case", [TestCase(cls=X, string="a" * i, expected=["a"] * i) for i in range(10)])
def test_list(case):
    execute_test_case(case)


X = Optional[list[Literal["a"]]]


@pytest.mark.parametrize(
    "case",
    [
        TestCase(cls=X, string="", expected=[]),
        TestCase(cls=X, string="a", expected=["a"]),
        TestCase(cls=X, string="aa", expected=["a", "a"]),
    ],
)
def test_optional_list(case):
    execute_test_case(case)


X = tuple[Literal["b"], Optional[list[Literal["a"]]]]


@pytest.mark.parametrize(
    "case",
    [
        TestCase(cls=X, string="b", expected=("b", [])),
        TestCase(cls=X, string="ba", expected=("b", ["a"])),
        TestCase(cls=X, string="baa", expected=("b", ["a", "a"])),
    ],
)
def test_optional_list_with_prefix(case):
    execute_test_case(case)


def test_dataclass():
    @dataclass(frozen=True)
    class X:
        x: Literal["a"]
        y: Literal["b"]

    case = TestCase(cls=X, string="ab", expected=X(x="a", y="b"))
    execute_test_case(case)


def test_backtracking():
    @dataclass(frozen=True)
    class X:
        x: Union[Literal["a"], Literal["aa"]]
        y: Literal["b"]

    case = TestCase(cls=X, string="aab", expected=X(x="aa", y="b"))
    execute_test_case(case)


@dataclass(frozen=True)
class X:
    x: Union[tuple[X, Literal["a"]], Literal["b"]]

    def __post_init__(self):
        # Some extra validation to make sure the class is being initialized correctly
        if self.x != "b":
            assert isinstance(self.x, tuple)
            assert isinstance(self.x[0], type(self))
            assert self.x[1] == "a"


def make_expected(num_a: int):
    return X(x="b") if num_a == 0 else X(x=(make_expected(num_a - 1), "a"))


@pytest.mark.parametrize("X, string, expected", [(X, "b" + "a" * num_a, make_expected(num_a)) for num_a in range(10)])
def test_recursive_b_ba_baa_etc(X, string, expected):
    case = TestCase(cls=X, string=string, expected=expected)
    cls = case.cls
    string1 = case.string
    expected1 = case.expected
    actual = parse(cls, string1)
    assert actual == expected1


@dataclass(frozen=True)
class X:
    x: tuple[Literal["a"], Union[tuple[Union[Literal["b"], Literal["a"]]], X]]


@pytest.mark.parametrize(
    "start,string",
    [
        (X, "aa"),
        (X, "aaa"),
        (X, "aaaa"),
        (X, "a" * 5),
        (X, "a" * 10),
        (X, "a" * 20),
        (X, "a" * 40),
        (X, "a" * 80)
    ],
)
def test_arithmetic_expression_does_not_fail(start, string):
    parse(start, string, build_tree=False)


def test_recursive_c_ca_cb_caa_cab_cba_cbb_etc():
    @dataclass(frozen=True)
    class X:
        x: Union[tuple[X, Literal["a"]], tuple[X, Literal["b"]], Literal["c"]]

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
    @dataclass(frozen=True)
    class X:
        x: Union[tuple[Y, Literal["a"]], tuple[Y, Literal["b"]], Literal["c"]]

    @dataclass(frozen=True)
    class Y:
        x: Z

    @dataclass(frozen=True)
    class Z:
        x: X

    resolve_types(X, Y, Z, globalns=globals(), localns=locals())

    execute_test_case(TestCase(cls=X, string="c", expected=X(x="c")))
    execute_test_case(TestCase(cls=X, string="ca", expected=X(x=(Y(x=Z(x=X(x="c"))), "a"))))
    execute_test_case(TestCase(cls=X, string="cb", expected=X(x=(Y(x=Z(x=X(x="c"))), "b"))))
    execute_test_case(
        TestCase(
            cls=X,
            string="caa",
            expected=X(x=(Y(x=Z(x=X(x=(Y(x=Z(x=X(x="c"))), "a")))), "a")),
        )
    )
    execute_test_case(
        TestCase(
            cls=X,
            string="cab",
            expected=X(x=(Y(x=Z(x=X(x=(Y(x=Z(x=X(x="c"))), "a")))), "b")),
        )
    )
    execute_test_case(
        TestCase(
            cls=X,
            string="cba",
            expected=X(x=(Y(x=Z(x=X(x=(Y(x=Z(x=X(x="c"))), "b")))), "a")),
        )
    )
    execute_test_case(
        TestCase(
            cls=X,
            string="cbb",
            expected=X(x=(Y(x=Z(x=X(x=(Y(x=Z(x=X(x="c"))), "b")))), "b")),
        )
    )
    execute_test_case(
        TestCase(
            cls=X,
            string="caaa",
            expected=X(x=(Y(x=Z(x=X(x=(Y(x=Z(x=X(x=(Y(x=Z(x=X(x="c"))), "a")))), "a")))), "a")),
        )
    )


def test_recursive_double_backtracking():
    @dataclass(frozen=True)
    class X:
        x: Union[tuple[X, Literal["a"]], Literal["b"], Literal["c"]]

    execute_test_case(TestCase(cls=X, string="b", expected=X(x="b")))
    execute_test_case(TestCase(cls=X, string="c", expected=X(x="c")))
    execute_test_case(TestCase(cls=X, string="ba", expected=X(x=(X(x="b"), "a"))))
    execute_test_case(TestCase(cls=X, string="ca", expected=X(x=(X(x="c"), "a"))))
    execute_test_case(TestCase(cls=X, string="baa", expected=X(x=(X(x=(X(x="b"), "a")), "a"))))
    execute_test_case(TestCase(cls=X, string="caa", expected=X(x=(X(x=(X(x="c"), "a")), "a"))))


def test_abd_cd():
    @dataclass(frozen=True)
    class X:
        x: tuple[Union[tuple[Literal["a"], Literal["b"]], Literal["c"]], Literal["d"]]

    execute_test_case(TestCase(cls=X, string="cd", expected=X(("c", "d"))))
    execute_test_case(TestCase(cls=X, string="abd", expected=X((("a", "b"), "d"))))


@dataclass(frozen=True)
class X:
    x: Union[tuple[Union[X, Literal["a"]], Literal["b"]], Literal["c"]]


@pytest.mark.parametrize(
    "cls,string,expected",
    [
        (X, "c", X("c")),
        (X, "cb", X((X("c"), "b"))),
        (X, "cbb", X((X((X("c"), "b")), "b"))),
        (X, "cbbb", X((X((X((X("c"), "b")), "b")), "b"))),
        (X, "cbbbb", X((X((X((X((X("c"), "b")), "b")), "b")), "b"))),
        (X, "cbbbbb", X((X((X((X((X((X("c"), "b")), "b")), "b")), "b")), "b"))),
        (X, "ab", X(("a", "b"))),
        (X, "abb", X((X(("a", "b")), "b"))),
        (X, "abbb", X((X((X(("a", "b")), "b")), "b"))),
        (X, "abbbb", X((X((X((X(("a", "b")), "b")), "b")), "b"))),
        (X, "abbbbb", X((X((X((X((X(("a", "b")), "b")), "b")), "b")), "b"))),
    ],
)
def test_recursive_nested_choice(cls, string, expected):
    result = parse(cls, string)
    assert result == expected


class TestRecursiveDouble1:
    @dataclass(frozen=True)
    class X:
        x: Union[tuple[TestRecursiveDouble1.X, TestRecursiveDouble1.X, Literal["a"]], Literal["b"]]

        def __post_init__(self):
            assert any(
                [
                    isinstance(self.x, tuple)
                    and isinstance(self.x[0], type(self))
                    and isinstance(self.x[1], type(self))
                    and self.x[2] == "a",
                    self.x == "b",
                ]
            )

    @pytest.mark.parametrize(
        "cls, string, expected, description",
        [
            (X, "b", X(x="b"), "single"),
            (X, "bba", X(x=(X(x="b"), X(x="b"), "a")), "double"),
            (X, "bbaba", X(x=(X(x=(X(x="b"), X(x="b"), "a")), X(x="b"), "a")), "triple"),
            (X, "bbabbaa", X(x=(X(x=(X(x="b"), X(x="b"), "a")), X(x=(X(x="b"), X(x="b"), "a")), "a")), "quadruple"),
            (X, "bbbaa", X(x=(X(x="b"), X(x=(X(x="b"), X(x="b"), "a")), "a")), "nested"),
        ],
    )
    def test_recursive_double1(self, cls, string, expected, description):
        execute_test_case(TestCase(cls=cls, string=string, expected=expected))

    @pytest.mark.parametrize(
        "cls, string, expected, description",
        [
            (X, "ba", X(x=(X(x="b"), X(x="b"), "a")), "single"),
            (X, "bbba", X(x=(X(x="b"), X(x="b"), "a")), "double"),
            (X, "bbbba", X(x=(X(x="b"), X(x="b"), "a")), "triple"),
        ],
    )
    @pytest.mark.skip
    def test_recursive_double1_fail(self, cls, string, expected, description):
        with pytest.raises(ValueError):
            execute_test_case(TestCase(cls=cls, string=string, expected=expected))


def test_recursive_double2():
    @dataclass(frozen=True)
    class X:
        x: Union[tuple[X, X], Literal["b"]]

    execute_test_case(TestCase(cls=X, string="b", expected=X(x="b")))
    execute_test_case(TestCase(cls=X, string="bb", expected=X(x=(X(x="b"), X(x="b")))))


@pytest.mark.skip
def test_recursive_with_absorbing_state():
    @dataclass(frozen=True)
    class X:
        x: Union[tuple[Y, Literal["a"]], Literal["b"]]

    @dataclass(frozen=True)
    class Y:
        x: Union[tuple[X, Literal["c"]], tuple[Z, Literal["d"]], Literal["e"]]

    @dataclass(frozen=True)
    class Z:
        x: Union[tuple[Z, Literal["f"]], Literal["g"]]

    resolve_types(X, Y, Z, globalns=globals(), localns=locals())

    execute_test_case(TestCase(cls=X, string="b", expected=X("b")))
    with pytest.raises(ValueError):
        execute_test_case(TestCase(cls=X, string="bb", expected=X("b")))
    execute_test_case(TestCase(cls=X, string="ea", expected=X((Y("e"), "a"))))
    execute_test_case(TestCase(cls=X, string="bca", expected=X((Y((X("b"), "c")), "a"))))
    with pytest.raises(ValueError):
        execute_test_case(TestCase(cls=X, string="bgda", expected=X((Y((Z("g"), "d")), "a"))))
    with pytest.raises(ValueError):
        execute_test_case(TestCase(cls=X, string="bgfda", expected=X((Y((Z((Z("g"), "f")), "d")), "a"))))
    with pytest.raises(ValueError):
        execute_test_case(
            TestCase(
                cls=X,
                string="bgfffda",
                expected=X((Y((Z((Z((Z("g"), "f")), "f")), "f")), "d")),
            )
        )
    execute_test_case(TestCase(cls=X, string="gda", expected=X((Y((Z("g"), "d")), "a"))))
    execute_test_case(TestCase(cls=X, string="gfda", expected=X((Y((Z((Z("g"), "f")), "d")), "a"))))
    execute_test_case(
        TestCase(
            cls=X,
            string="gffda",
            expected=X((Y((Z((Z((Z("g"), "f")), "f")), "d")), "a")),
        )
    )
    execute_test_case(
        TestCase(
            cls=X,
            string="gfffda",
            expected=X((Y((Z((Z((Z((Z("g"), "f")), "f")), "f")), "d")), "a")),
        )
    )


@dataclass(frozen=True)
class X:
    elements: Optional[SepList[Literal["1"], Literal[","]]]


@pytest.mark.parametrize(
    "start, string, expected",
    [
        (X, "", X(elements=None)),
        (X, "1", X(elements=SepList(first="1", rest=()))),
        (X, "1,1", X(elements=SepList(first="1", rest=((",", "1"),)))),  # (X, "[1,1"),
    ],
)
def test_sep_list(start, string, expected):
    execute_test_case(TestCase(cls=start, string=string, expected=expected))


def test_json_slow_execution_when_recursion_is_too_greedy():
    # Relevant commit hash: 64bb06631f95ea0552b78ee45da2212609ea2535
    # Ultra-greedy recursion leads to exponential execution time. Consider a repetition of a choice (based on the JSON
    # grammar):
    @dataclass
    class GreedPunisher:
        lbr: Literal["["]
        # elements: list[GreedPunisher | Literal["1"]]
        elements: list[Union[GreedPunisher, Literal["1"]]]

    # The parser will try to match as the element of the list as many times as possible. The difference between greedy
    # and ultra-greedy recursion is in how it handles an inevitable mismatch.
    #
    # - In the (non-ultra-)greedy case, as soon as the parser encounters a mismatch, it will yield all the matches it
    # has found so far.
    #
    # - In the ultra-greedy case, as soon as the parser encounters a mismatch, it will backtrack and to match the
    # previous repetition of the choice a different way. If this fails, it will backtrack again with the
    # previous-previous repetition, and so on. Only once it has gone all the way back to the first repetition of the
    # choice and tried all possible ways of matching all repetitions prior to the initial mismatch (the one that
    # triggered this whole thing), will it give up and yield the match that the non-ultra-greedy parser would have
    # yielded right away.

    # Slow
    string = "[1[[[[[1"
    parse(GreedPunisher, string)

    # Fast
    string = "[[[[[1"
    parse(GreedPunisher, string)


# Counterparts to Rust tests

# #[test]
# fn test_sequence() {
#     let literal1 = Literal { value: "abc".to_string() };
#     let literal2 = Literal { value: "def".to_string() };
#     let sequence = Sequence { args: vec![0, 1] };
#     let config = Config {
#         symbol_table: vec![literal1, literal2].into_iter().enumerate().map(|(i, x)| (i as Id, Box::new(x) as Box<dyn Combinator>)).collect(),
#     };
#     let mut session = Session::new();
#     let state = State::new();
#     let result = sequence.parse_generator(2, &"abcdef".to_string(), &state, &config, &mut session).unwrap();
#     assert_eq!(result.value, PostponedInit { id: 2, items: vec![Arg::PostponedInit(PostponedInit { id: 0, items: vec![Arg::String("abc".to_string())] }), Arg::PostponedInit(PostponedInit { id: 1, items: vec![Arg::String("def".to_string())] })] });
#     assert_eq!(result.leftover, "".to_string());
# }
def test_sequence():
    literal1 = Literal["abc"]
    literal2 = Literal["def"]
    sequence = tuple[literal1, literal2]
    assert parse(sequence, "abcdef") == ("abc", "def")
