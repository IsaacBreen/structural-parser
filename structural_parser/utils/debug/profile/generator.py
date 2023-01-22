"""
Utilities for recording useful statistics from generators.
"""

from __future__ import annotations

import atexit
import textwrap
import time
from dataclasses import dataclass
from dataclasses import field
from functools import partial
from types import TracebackType
from typing import *

import numpy as np


@dataclass(frozen=False)
class GeneratorCallProfile:
    """
    A class for recording statistics about a single generator call.
    """

    generator: Generator = field()
    start_time: float = field(default_factory=time.time)
    end_time: float = field(default=None)
    yield_count: int = field(default=0)
    yield_times: list[float] = field(default_factory=list)
    yield_values: list[Any] = field(default_factory=list)
    exception: BaseException | None = field(default=None)
    exception_time: float | None = field(default=None)
    exception_traceback: TracebackType | None = field(default=None)
    return_value: Any | None = field(default=None)
    return_time: float | None = field(default=None)
    return_traceback: TracebackType | None = field(default=None)

    def __iter__(self) -> Iterator[Any]:
        """
        Iterate over the generator, recording statistics.
        """
        try:
            while True:
                yield_time = time.time()
                yield_value = next(self.generator)
                self.yield_count += 1
                self.yield_times.append(yield_time)
                self.yield_values.append(yield_value)
                yield yield_value
        except StopIteration as e:
            self.return_value = e.value
            self.return_time = time.time()
            self.return_traceback = e.__traceback__
        except BaseException as e:
            self.exception = e
            self.exception_time = time.time()
            self.exception_traceback = e.__traceback__
            raise
        finally:
            self.end_time = time.time()


@dataclass(frozen=True)
class GeneratorProfile:
    """
    A class for recording statistics about generators.
    """

    function: Callable[..., Generator] = field()
    instances: list[GeneratorCallProfile] = field(default_factory=list)

    def __call__(self, *args: Any, **kwargs: Any) -> GeneratorCallProfile:
        """
        Call the function, recording statistics.
        """
        generator = self.function(*args, **kwargs)
        generator_profile = GeneratorCallProfile(generator)
        self.instances.append(generator_profile)
        return generator_profile

    def __post_init__(self) -> None:
        atexit.register(self.print_stats)

    def print_stats(self) -> None:
        """
        Print statistics about the generator.
        """
        print(f"Generator profile for {self.function.__name__}:")
        print(f"  Total calls: {len(self.instances)}")
        # Gather statistics for fast access.
        yield_counts = np.array([instance.yield_count for instance in self.instances])
        mean_yield_times = np.array(
            [np.mean(instance.yield_times) for instance in self.instances]
        )
        # Print statistics.
        indented_print = lambda x: print(textwrap.indent(x))
        print("stats.describe")
        # indented_print(stats.describe(yield_counts, nan_policy="omit"))
        print(
            f"Number of duds (non-yielding calls): {sum(yield_counts == 0)} out of {len(yield_counts)}" +
            f" ({sum(yield_counts == 0) / len(yield_counts) * 100:.2f}%)" if len(yield_counts) > 0 else ""
        )
        print("Mean yield times:")
        # indented_print(stats.describe(mean_yield_times))


def profile_generator(
    function: Optional[Callable[..., Generator]] = None
) -> GeneratorProfile | Callable[..., Generator]:
    """
    Decorator for recording statistics about generators.
    """
    if function is None:
        return partial(profile_generator)
    return GeneratorProfile(function)
