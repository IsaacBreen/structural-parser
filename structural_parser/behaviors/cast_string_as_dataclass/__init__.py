import pyximport

from structural_parser.behaviors.cast_string_as_dataclass.generators.choice import (
    choice_cast,
)
from structural_parser.behaviors.cast_string_as_dataclass.generators.core import (
    structural_string_cast_generator,
)
from structural_parser.behaviors.cast_string_as_dataclass.generators.repeat import (
    repeat_cast,
)
from structural_parser.behaviors.cast_string_as_dataclass.generators.sequential import (
    sequential_cast,
)

pyximport.install(
    # pyimport=True,
    pyimport=True,
    pyximport=True,
    language_level="3str",
)

from .friendly import cast
from . import implementations
