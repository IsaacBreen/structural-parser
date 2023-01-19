from __future__ import annotations

from copy import copy
from typing import Any

from cachetools import cached
from immutabledict import immutabledict

from attrs import define, field
from structural_parser.structures.result import Result
from structural_parser.utils.nothing import Nothing



@define(frozen=True)
class ParseArgs:
    value: Any
    tos: Any


@define(frozen=True)
# @define(unsafe_hash=True)
class State:
    skip: tuple[ParseArgs, ...] = field(default=())
    left_inject: immutabledict[ParseArgs, Result] = field(factory=immutabledict, converter=immutabledict)


    def replace(
        self,
        skip: tuple[ParseArgs, ...] = Nothing,
        left_inject: immutabledict[ParseArgs, Result] = Nothing,
    ) -> State:
        return State(
            skip=skip if skip is not Nothing else self.skip,
            left_inject=left_inject if left_inject is not Nothing else self.left_inject,
        )
        # new_self = copy(self)
        # if skip is not Nothing:
        #     new_self.skip = skip
        # if left_inject is not Nothing:
        #     new_self.left_inject = left_inject
        # return new_self
        #
        #
        #
