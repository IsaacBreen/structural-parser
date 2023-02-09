"""
JAX-like tree utilities.

A simple example:

```python
>>> from rich import print # Not required, but makes the output look nicer
>>> tree = {"my number": 1, "my tuple": (2, 3), "my list": [4, 5], "my dict": {"a": 6, "b": 7}}
>>> prim_tree, aux_data, types = tree_primitivize(tree)
>>> print(prim_tree)
(1, (2, 3), (4, 5), (6, 7))
>>> print(aux_data)
NodeWithData(
    data=('my number', 'my tuple', 'my list', 'my dict'),
    children=(
        None,
        NodeWithData(data=None, children=(None, None)),
        NodeWithData(data=None, children=(None, None)),
        NodeWithData(data=('a', 'b'), children=(None, None))
    )
)
>>> print(types)
NodeWithData(
    data=<class 'dict'>,
    children=(
        <class 'int'>,
        NodeWithData(
            data=<class 'tuple'>,
            children=(<class 'int'>, <class 'int'>)
        ),
        NodeWithData(
            data=<class 'list'>,
            children=(<class 'int'>, <class 'int'>)
        ),
        NodeWithData(
            data=<class 'dict'>,
            children=(<class 'int'>, <class 'int'>)
        )
    )
)

```

A more complex example:

```python
>>> @dataclass
... class X:
...     a: int
...     b: int
...
>>> tree = (1, (2, {"a": [3, 4], "x": X(5, 6)}))
>>> prim_tree, aux_data, types = tree_primitivize(tree)
>>> tree_reconstructed = tree_unprimitivize(prim_tree, aux_data, types)
>>> assert tree_reconstructed == tree
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable
from typing import Generic
from typing import MutableMapping
from typing import NamedTuple
from typing import Optional
from typing import Type
from typing import TypeVar
from typing import Union

from typing_extensions import TypeVarTuple

from structural_parser.utils.dataclass_protocol import DataclassProtocol

T = TypeVar("T")
U = TypeVar("U")
Ts = TypeVarTuple("Ts")

Primitive = TypeVar("Primitive")

Node = TypeVar("Node")
Leaf = TypeVar("Leaf")
AuxData = TypeVar("AuxData")

PrimitiveTree = Union[Leaf, tuple["PrimitiveTree", ...]]
AuxDataTree = Union[AuxData, tuple["AuxDataTree", ...]]


class NodeWithData(NamedTuple):
    """A node with data."""

    data: T
    children: tuple


class PrimitivizedNode(NamedTuple):
    """A primitivized node."""

    children: tuple[Primitive, ...]
    aux_data: Optional[AuxData] = None


class PrimitivizedTree(NamedTuple):
    """A primitivized tree."""

    tree: PrimitiveTree
    aux_data: NodeWithData[AuxData, tuple[NodeWithData[AuxData]], ...] | None
    types: NodeWithData[Type[Node], tuple[NodeWithData[Type[Node]]], ...] | None


@dataclass(frozen=True)
class PytreeRegistration(Generic[Node, AuxData, Primitive]):
    """Registration for a type that provides functions to primitivize and unprimitivize instances of that type."""

    primitivize: Callable[[Node], PrimitivizedNode[Primitive, AuxData]]
    unprimitivize: Callable[[Type[Node], PrimitivizedNode[Primitive, AuxData]], Node]


@dataclass(frozen=True)
class PytreeRegistry(Generic[Primitive]):
    """Registry for Pytree nodes."""

    registrations: MutableMapping[Type[Node], PytreeRegistration]

    def get_registration(self, node_type: type) -> PytreeRegistration:
        """Get a registration."""
        return self.registrations[node_type]

    def register_pytree_node(
        self,
        node_type: type,
        primitivize: Callable[[Node], PrimitivizedNode[Primitive, AuxData]],
        unprimitivize: Callable[[Type[Node], PrimitivizedNode[Primitive, AuxData]], Node],
    ):
        """Register a node type."""
        self.registrations[node_type] = PytreeRegistration(primitivize, unprimitivize)

    def node_primitivize(self, node: Node) -> PrimitivizedNode[Primitive, AuxData]:
        """primitivize a node."""
        return self.get_registration(type(node)).primitivize(node)

    def node_unprimitivize(self, node_type: type, children: tuple[Node, ...], aux_data: AuxData) -> Node:
        """Unprimitivize a node."""
        return self.get_registration(node_type).unprimitivize(node_type, PrimitivizedNode(children, aux_data))

    def tree_primitivize(self, node: Node) -> PrimitivizedTree:
        """Primitivize a tree."""
        if self.is_leaf(node):
            return PrimitivizedTree(node, None, type(node))
        node_obj = self.node_primitivize(node)
        children_obj = tuple(self.tree_primitivize(child) for child in node_obj.children)
        children_tree = tuple(child.tree for child in children_obj)
        children_aux_data = tuple(child.aux_data for child in children_obj)
        children_types = tuple(child.types for child in children_obj)
        aux_data: NodeWithData[AuxData] = NodeWithData(node_obj.aux_data, children_aux_data)
        types: NodeWithData[Type[Node]] = NodeWithData(type(node), children_types)
        return PrimitivizedTree(children_tree, aux_data, types)

    def tree_unprimitivize(
        self,
        tree: PrimitiveTree,
        aux_data: NodeWithData[AuxData, tuple[NodeWithData[AuxData], ...]],
        types: NodeWithData[Type[Node], tuple[NodeWithData[Type[Node], ...]]],
    ) -> Node:
        """Unprimitivize a tree."""
        children = tuple(
            self.tree_unprimitivize(child, aux_data_child, types_child) if not self.is_leaf(child) else child
            for child, aux_data_child, types_child in zip(tree, aux_data.children, types.children)
        )
        return self.node_unprimitivize(types.data, children, aux_data.data)

    def tree_map_nodes(self, f: Callable[[Type[Node], tuple[T], AuxData], T], node: Node) -> T:
        """Map a function over a tree."""
        node_obj = self.node_primitivize(node)
        children = tuple(self.tree_map_nodes(f, child) for child in node.children)
        return f(type(node), children, node_obj.aux_data)

    def is_leaf(self, node: Node) -> bool:
        """Check if a node is a leaf."""
        return type(node) not in self.registrations


default_registry = PytreeRegistry(registrations={})

register_pytree_node = default_registry.register_pytree_node
node_primitivize = default_registry.node_primitivize
node_unprimitivize = default_registry.node_unprimitivize
tree_primitivize = default_registry.tree_primitivize
tree_unprimitivize = default_registry.tree_unprimitivize

# Types supported by default:
# - list
# - tuple
# - dict
# - TypedDict
# - namedtuple
# - dataclass
# - None

register_pytree_node(list, lambda node: PrimitivizedNode(tuple(node), None), lambda cls, prim: list(prim.children))
register_pytree_node(tuple, lambda node: PrimitivizedNode(node, None), lambda cls, prim: tuple(prim.children))
register_pytree_node(
    dict,
    lambda node: PrimitivizedNode(tuple(node.values()), tuple(node.keys())),
    lambda cls, prim: cls(zip(prim.aux_data, prim.children)),
)
register_pytree_node(
    type(None),
    lambda node: PrimitivizedNode(tuple(), None),
    lambda cls, prim: None,
)
register_pytree_node(
    DataclassProtocol,
    lambda node: PrimitivizedNode(tuple(node.__dict__.values()), tuple(node.__dict__.keys())),
    lambda cls, prim: cls(**dict(zip(prim.aux_data, prim.children))),
)
