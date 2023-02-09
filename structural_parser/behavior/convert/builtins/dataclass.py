from __future__ import annotations

from dataclasses import is_dataclass
from dataclasses import is_dataclass
from typing import Any
from typing import Any
from typing import Any
from typing import ClassVar
from typing import Generator
from typing import Literal
from typing import get_origin

from cachetools import cached
from typing_inspect import is_generic_type

from structural_parser.behavior.parse.structures.combinator.sequence import SequenceProxy
from structural_parser.behavior.parse.structures.traits import Combinator
from structural_parser.behavior.parse.structures.traits import CombinatorConvertor
from structural_parser.structures.dataclasses import METADATA_KEY
from structural_parser.structures.dataclasses import get_matcher
from structural_parser.utils.resolve_types import fields
from structural_parser.utils.resolve_types import fields
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode
from structural_parser.utils.tree_util.registry import PrimitivizedNode


class DataclassSequence(CombinatorConvertor):
    __node_behaviour__: ClassVar[Literal["sequence", "choice", "repeat"]] = "sequence"

    @staticmethod
    def __target_check__(cls: type) -> bool:
        """
        Check if the class is a dataclass.

        Args:
            cls: The class to check.

        Returns:
            True if the class is a dataclass.
        """
        return is_dataclass(cls) or is_generic_type(cls) and is_dataclass(get_origin(cls))

    @staticmethod
    def flatten(self) -> PrimitivizedNode:
        """
        Expose the dataclass fields as children of the node.

        Args:
            self: The node to primitivize

        Returns:
            The exposed children.
        """
        return PrimitivizedNode(children=tuple(get_matcher(field) for field in fields(self)), aux_data=self)

    @staticmethod
    @cached(cache={})
    def convert(node: PrimitivizedNode, id: int) -> Combinator:
        """
        Convert the dataclass fields into a combinator.

        Args:
            node: The node to convert.

        Returns:
            The combinator.
        """
        return SequenceProxy(node.children, id=id)

    @staticmethod
    def unflatten(node: PrimitivizedNode) -> ~Generator[Any, Any, Any]:
        """
        Initialize the dataclass.

        Args:
            children: The dataclass fields.
            aux_data: The dataclass.

        Returns:
            The initialized dataclass.
        """
        cls = node.aux_data
        children = node.children
        # Zip the arguments with the dataclass field names
        kwargs = {}
        for field, argument in zip(fields(cls), children):
            # Apply a converter if one is defined
            if converter := field.metadata.get(METADATA_KEY, {}).get("converter"):
                argument = converter(argument)
            kwargs[field.name] = argument
        value = cls(**kwargs)
        # If the dataclass has a validator defined, ensure it passes
        if hasattr(value, "__validator__") and not value.__validator__():
            return
        # Return the dataclass
        return value
