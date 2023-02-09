from __future__ import annotations

import pathlib
import re
from structural_parser.structures.dataclasses import dataclass
from typing import Any
from typing import Generator
from typing import Literal
from typing import Optional
from typing import Union

from structural_parser.behaviors.cast_string_as_dataclass.implementation_registry import terminals
from structural_parser.behaviors.cast_string_as_dataclass.primitive_nodes.traits import Terminal
from structural_parser.structures.config import Config
from structural_parser.structures.dataclasses import field
from structural_parser.structures.funcresult import FuncResult
from structural_parser.structures.funcresult import err
from structural_parser.structures.funcresult import ok
from structural_parser.structures.result import Result
from structural_parser.structures.state import State
from structural_parser.structures.statefulstring import StatefulString
from structural_parser.useful.separated_list import SepList
from structural_parser.useful.token import Token
from structural_parser.useful.token import token
from structural_parser.utils.resolve_types import resolve_types
from structural_parser.utils.typing import T
from structural_parser.utils.typing import U

"""
json[JsonObject]: "{" ~ members? "}" { JsonObject(members or []) }
members[JsonMembers]: member ~ ("," ~ member)* { JsonMembers([member] + members) }
member[JsonMember]: string ":" ~ value { JsonMember(string, value) }
value[JsonValue]: string | number | object | array | "true" | "false" | "null"
object[JsonObject]: "{" ~ members? "}" { JsonObject(members or []) }
array[JsonArray]: "[" ~ elements? "]" { JsonArray(elements or []) }
elements[JsonElements]: value ~ ("," ~ value)* { JsonElements([value] + elements) }
string[JsonString]: '"' ~ chars:CHAR* '"' { JsonString('"' + chars + '"') }
number[JsonNumber]: NUMBER { JsonNumber(number.string) }
"""


@dataclass(frozen=True)
class Json:
    value: Union[JsonObject, JsonArray]


@dataclass(frozen=True)
class JsonObject:
    lbr: Token[Literal["{"]] = field(repr=False)
    members: Optional[SepList[JsonMember, Token[Literal[","]]]] = field()
    rbr: Token[Literal["}"]] = field(repr=False)


@dataclass(frozen=True)
class JsonMember:
    key: JsonString = field()
    colon: Token[Literal[":"]] = field(repr=False)
    value: JsonValue = field()


@dataclass(frozen=True)
class JsonArray:
    lbr: Token[Literal["["]] = field(repr=False)
    elements: Optional[SepList[JsonValue, Token[Literal[","]]]] = field()
    rbr: Token[Literal["]"]] = field(repr=False)


@dataclass(frozen=True)
class JsonValue:
    value: Union[JsonObject, JsonArray, JsonString, JsonNumber, JsonBoolean, JsonNull]


@dataclass(frozen=True)
class JsonString:
    value_with_quotes: str = field(matcher=re.compile(r'"[^"]*"'))


@dataclass(frozen=True)
class JsonNumber:
    value: int = field(matcher=re.compile(r"\d+(?!\d)"), converter=int)


@dataclass(frozen=True)
class JsonBoolean:
    value: Token[Literal["true", "false"]]


@dataclass(frozen=True)
class JsonNull:
    value: Token[Literal["null"]]


'''
@subheader """\
from ast import literal_eval

from pegen.grammar import (
    Alt,
    Cut,
    Forced,
    Gather,
    Group,
    Item,
    Lookahead,
    LookaheadOrCut,
    MetaTuple,
    MetaList,
    NameLeaf,
    NamedItem,
    NamedItemList,
    NegativeLookahead,
    Opt,
    Plain,
    PositiveLookahead,
    Repeat0,
    Repeat1,
    Rhs,
    Rule,
    RuleList,
    RuleName,
    Grammar,
    StringLeaf,
)
"""

start[Grammar]: grammar ENDMARKER { grammar }

grammar[Grammar]:
    | metas rules { Grammar(rules, metas) }
    | rules { Grammar(rules, []) }

metas[MetaList]:
    | meta metas { [meta] + metas }
    | meta { [meta] }

meta[MetaTuple]:
    | "@" NAME NEWLINE { (name.string, None) }
    | "@" a=NAME b=NAME NEWLINE { (a.string, b.string) }
    | "@" NAME STRING NEWLINE { (name.string, literal_eval(string.string)) }

rules[RuleList]:
    | rule rules { [rule] + rules }
    | rule { [rule] }

rule[Rule]:
    | rulename memoflag? ":" alts NEWLINE INDENT more_alts DEDENT {
          Rule(rulename[0], rulename[1], Rhs(alts.alts + more_alts.alts), memo=opt) }
    | rulename memoflag? ":" NEWLINE INDENT more_alts DEDENT {
          Rule(rulename[0], rulename[1], more_alts, memo=opt) }
    | rulename memoflag? ":" alts NEWLINE { Rule(rulename[0], rulename[1], alts, memo=opt) }

rulename[RuleName]:
    | NAME annotation { (name.string, annotation) }
    | NAME { (name.string, None) }

# In the future this may return something more complicated
memoflag[str]:
    | '(' "memo" ')' { "memo" }

alts[Rhs]:
    | alt "|" alts { Rhs([alt] + alts.alts)}
    | alt { Rhs([alt]) }

more_alts[Rhs]:
    | "|" alts NEWLINE more_alts { Rhs(alts.alts + more_alts.alts) }
    | "|" alts NEWLINE { Rhs(alts.alts) }

alt[Alt]:
    | items '$' action { Alt(items + [NamedItem(None, NameLeaf('ENDMARKER'))], action=action) }
    | items '$' { Alt(items + [NamedItem(None, NameLeaf('ENDMARKER'))], action=None) }
    | items action { Alt(items, action=action) }
    | items { Alt(items, action=None) }

items[NamedItemList]:
    | named_item items { [named_item] + items }
    | named_item { [named_item] }

named_item[NamedItem]:
    | NAME annotation '=' ~ item {NamedItem(name.string, item, annotation)}
    | NAME '=' ~ item {NamedItem(name.string, item)}
    | item {NamedItem(None, item)}
    | forced=forced_atom {NamedItem(None, forced)}
    | it=lookahead {NamedItem(None, it)}

forced_atom[Forced]:
    | '&''&' ~ atom {Forced(atom)}

lookahead[LookaheadOrCut]:
    | '&' ~ atom {PositiveLookahead(atom)}
    | '!' ~ atom {NegativeLookahead(atom)}
    | '~' {Cut()}

item[Item]:
    | '[' ~ alts ']' {Opt(alts)}
    |  atom '?' {Opt(atom)}
    |  atom '*' {Repeat0(atom)}
    |  atom '+' {Repeat1(atom)}
    |  sep=atom '.' node=atom '+' {Gather(sep, node)}
    |  atom {atom}

atom[Plain]:
    | '(' ~ alts ')' {Group(alts)}
    | NAME {NameLeaf(name.string) }
    | STRING {StringLeaf(string.string)}

# Mini-grammar for the actions and annotations

action[str]: "{" ~ target_atoms "}" { target_atoms }
annotation[str]: "[" ~ target_atoms "]" { target_atoms }

target_atoms[str]:
    | target_atom target_atoms { target_atom + " " + target_atoms }
    | target_atom { target_atom }

target_atom[str]:
    | "{" ~ atoms=target_atoms? "}" { "{" + (atoms or "") + "}" }
    | "[" ~ atoms=target_atoms? "]" { "[" + (atoms or "") + "]" }
    | NAME "*" { name.string + "*" }
    | NAME { name.string }
    | NUMBER { number.string }
    | STRING { string.string }
    | "?" { "?" }
    | ":" { ":" }
    | !"}" !"]" OP { op.string }
'''


@dataclass(frozen=True)
class Grammar:
    leading_newlines: Optional[NEWLINE]
    rules: RuleList
    metas: MetaList


@dataclass(frozen=True)
class MetaList:
    metas: tuple[MetaTuple, ...]


@dataclass(frozen=True)
class MetaTuple:
    ampersand: Token[Literal["@"]]
    name: NameLeaf
    value: Optional[Union[NameLeaf, StringLeaf]]
    newline: NEWLINE


@dataclass(frozen=True)
class RuleList:
    rules: tuple[Rule, ...]


@dataclass(frozen=True)
class Rule:
    name: RuleName
    memoflag: Optional[MemoFlag]
    colon: Token[Literal[":"]]
    rhs: Rhs


@dataclass(frozen=True)
class RuleName:
    name: NameLeaf
    annotation: Optional[Annotation]


@dataclass(frozen=True)
class MemoFlag:
    lbr: Token[Literal["("]]
    memo: Token[Literal["memo"]]
    rbr: Token[Literal[")"]]


@dataclass(frozen=True)
class Rhs:
    alts: Optional[Alts]
    newline: NEWLINE
    more_alts: Optional[tuple[INDENT, MoreAlts, DEDENT]]

    def __validator__(self):
        return self.alts is not None or self.more_alts is not None


@dataclass(frozen=True)
class Alts:
    alts: SepList[Alt, Token[Literal["|"]]]


@dataclass(frozen=True)
class MoreAlts:
    first_line: tuple[Token[Literal["|"]], Alts, NEWLINE]
    rest: tuple[tuple[DENT, Token[Literal["|"]], Alts, NEWLINE], ...]


@dataclass(frozen=True)
class Alt:
    items: tuple[NamedItem, tuple[NamedItem, ...]]
    peso: Optional[Token[Literal["$"]]]
    action: Optional[Action]


@dataclass(frozen=True)
class NamedItem:
    value: tuple[
               Optional[tuple[NameLeaf, Optional[Annotation], Token[Literal["="]]]], Item
           ] | ForcedAtom | Lookahead


@dataclass(frozen=True)
class ForcedAtom:
    forced: tuple[Token[Literal["&"]], Token[Literal["&"]], Atom]


@dataclass(frozen=True)
class Lookahead:
    lookahead: tuple[Token[Literal["&", "!"]], Atom] | tuple[Token[Literal["~"]]]


@dataclass(frozen=True)
class Item:
    value: Union[
        tuple[Token[Literal["["]], Alts, Token[Literal["]"]]],
        tuple[Atom, Token[Literal["?"]]],
        tuple[Atom, Token[Literal["*"]]],
        tuple[Atom, Token[Literal["+"]]],
        tuple[Atom, Token[Literal["."]], Atom, Token[Literal["+"]]],
        Atom,
    ]


@dataclass(frozen=True)
class Atom:
    value: Union[
        tuple[
            Token[Literal["("]],
            SepList[
                Alts, tuple[Optional[NEWLINE], Token[Literal["|"]], Optional[NEWLINE]]
            ],
            Token[Literal[")"]],
        ],
        NameLeaf,
        StringLeaf,
    ]


# Mini-grammar for the actions and annotations


@dataclass(frozen=True)
class Action:
    lbr: Token[Literal["{"]]
    target_atoms: TargetAtoms
    rbr: Token[Literal["}"]]


@dataclass(frozen=True)
class Annotation:
    lbr: Token[Literal["["]]
    target_atoms: TargetAtoms
    rbr: Token[Literal["]"]]


@dataclass(frozen=True)
class TargetAtoms:
    atoms: SepList[TargetAtom, Token[Literal[" "]]]


@dataclass(frozen=True)
class TargetAtom:
    value: Union[
        tuple[Token[Literal["{"]], Optional[TargetAtoms], Token[Literal["}"]]],
        tuple[Token[Literal["["]], Optional[TargetAtoms], Token[Literal["]"]]],
        tuple[NameLeaf, Token[Literal["*"]]],
        NameLeaf,
        Number,
        StringLeaf,
        Token[Literal["?"]],
        Token[Literal[":"]],
        Op,
    ]


@dataclass(frozen=True)
class NameLeaf:
    name: str = token(matcher=re.compile(r"[a-zA-Z_][a-zA-Z0-9_]*"))


@dataclass(frozen=True)
class StringLeaf:
    string: str = token(matcher=re.compile(r"'[^']*'|\"[^\"]*\""))


@dataclass(frozen=True)
class Number:
    value: Token[float] = token(
        matcher=re.compile(r"-?(([1-9]\d*)|0)(\.\d+)?(e[+-]?\d+)?"), converter=float
    )


@dataclass(frozen=True)
class Op:
    op: str = token(matcher=re.compile(r"[^\s\[\]{}]+"))


@terminals.register
class INDENT(Terminal):
    def __target_check__(value: Any, /) -> bool:
        return value is __class__

    def generate_casts(
        self: str | StatefulString,
        value: T,
        *,
        state: State,
        config: Config
    ) -> Generator[Result[U], None, None]:
        if not isinstance(value, StatefulString):
            value = StatefulString(value)
        assert isinstance(value, StatefulString)
        # Split the string into the indentation and the leftover
        num_spaces = len(
            re.compile(r"[^\S\n\r]*")
            .match(value.actual_string, pos=value.start)
            .group()
        )
        indent = value[:num_spaces]
        leftover = value[num_spaces:]
        # The number of spaces in the current line must be greater than the previous indent.
        if len(value.indent_stack) > 0 and num_spaces > value.indent_stack[-1]:
            # Push the new indent onto the stack
            leftover = leftover.replace(
                indent_stack=(*leftover.indent_stack, num_spaces)
            )
            # Yield the new value
            yield Result(value=indent, leftover=leftover, flow=state.flow)


@terminals.register
class DEDENT(Terminal):
    def __target_check__(value: Any, /) -> bool:
        return value is __class__

    def generate_casts(cls: str, value: T, *: State, state: Config) -> Generator[Result[U], None, None]:
        if not isinstance(value, StatefulString):
            value = StatefulString(value)
        assert isinstance(value, StatefulString)
        # Split the string into the indentation and the leftover
        num_spaces = len(
            re.compile(r"[^\S\n\r]*")
            .match(value.actual_string, pos=value.start)
            .group()
        )
        indent = value[:num_spaces]
        leftover = value[num_spaces:]
        # The number of spaces in the current line must be equal to the second-to-last indent.
        if len(value.indent_stack) >= 2 and num_spaces == value.indent_stack[-2]:
            # Pop the indent stack
            leftover = leftover.replace(indent_stack=value.indent_stack[:-1])
            # Yield the new value
            yield Result(value=indent, leftover=leftover)


@terminals.register
class DENT(Terminal):
    def __target_check__(value: Any, /) -> bool:
        return value is __class__

    def generate_casts(cls: str, value: T, *, state: State, config: Config) -> Generator[Result[U], None, None]:
        if not isinstance(value, StatefulString):
            value = StatefulString(value)
        assert isinstance(value, StatefulString)
        # Split the string into the newline/indent and the leftover
        num_spaces = len(
            re.compile(r"[^\S\n\r]*")
            .match(value.actual_string, pos=value.start)
            .group()
        )
        indent = value[:num_spaces]
        leftover = value[num_spaces:]
        # The number of spaces in the current line must be equal to the last indent.
        if len(value.indent_stack) >= 1 and num_spaces == value.indent_stack[-1]:
            # Yield the new value
            yield Result(value=indent, leftover=leftover, flow=state.flow)


@dataclass(frozen=True)
class NEWLINE:
    """
    Matches blank lines and comments.
    """

    value: str = field(matcher=re.compile(r"([^\S\n]*(#[^\n]*)?\n)+"))


resolve_types(
    NEWLINE,
    Op,
    Number,
    StringLeaf,
    NameLeaf,
    TargetAtom,
    TargetAtoms,
    Annotation,
    Action,
    Atom,
    Item,
    Lookahead,
    ForcedAtom,
    NamedItem,
    Alt,
    MoreAlts,
    Alts,
    Rhs,
    MemoFlag,
    RuleName,
    Rule,
    RuleList,
    MetaTuple,
    MetaList,
    Grammar,
    globalns=globals(),
    localns=locals(),
)
#
# cast(tuple[Number], StatefulString("123"))
# cast(tuple[Number, NEWLINE, INDENT, Number, NEWLINE, DEDENT, Number], "123\n   123\n123")
# cast(Grammar, "rulename: abc\n")
# cast(Grammar, "rulename: ab | cd\n")
# cast(Grammar, "rulename: ab | cd\n |  ef\n | gh\n")
# cast(Grammar, "x:z\n |y\n")
# cast(Grammar, "rulename:\n | cd\n |  ef\n | gh\n")

python_grammar = open(pathlib.Path(__file__).parent / "python.gram").read()
# cast(Grammar, python_grammar)
