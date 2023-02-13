import pathlib
from lark import Lark, Transformer

json_grammar = r"""
    ?value: dict
          | list
          | string
          | SIGNED_NUMBER      -> number
          | "true"             -> true
          | "false"            -> false
          | "null"             -> null

    list : "[" [value ("," value)*] "]"

    dict : "{" [pair ("," pair)*] "}"
    pair : string ":" value

    string : ESCAPED_STRING

    %import common.ESCAPED_STRING
    %import common.SIGNED_NUMBER
    %import common.WS
    %ignore WS
    """

class TreeToJson(Transformer):
    def string(self, s):
        (s,) = s
        return s[1:-1]
    def number(self, n):
        (n,) = n
        return float(n)

    list = list
    pair = tuple
    dict = dict

    null = lambda self, _: None
    true = lambda self, _: True
    false = lambda self, _: False

json_parser = Lark(json_grammar, start='value', parser='lalr', transformer=TreeToJson())

def test_lark_json():
    with open(pathlib.Path(__file__).parent.parent.parent / "data" / "json" / "generated_5000.json") as f:
        tree = json_parser.parse(f.read())
        # TreeToJson().transform(tree)
        print("Lark JSON OK")

if __name__ == "__main__":
    # Benchmark
    import timeit
    print(timeit.timeit("test_lark_json()", setup="from __main__ import test_lark_json", number=1))