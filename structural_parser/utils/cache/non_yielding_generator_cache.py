from __future__ import annotations
from __future__ import generator_stop

import functools
from typing import Callable
from typing import Optional

from structural_parser.utils.debug.profile.hit import hits


def cache_duds(
    func: Optional[Callable] = None, /, key: Callable = lambda *args, **kwargs: (args, tuple(sorted(kwargs.items())))
):
    """
    A decorator that avoids constructing non-yielding generators.
    """
    if func is None:
        return functools.partial(cache_duds, key=key)

    keyfn = key  # Rename for clarity (other cache libraries use key as a parameter name, which is the only reason I did).
    generator_yields_when_called_with = {}

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        key = keyfn(*args, **kwargs)
        if has_yielded(key):
            yield from func(*args, **kwargs)
        elif does_not_yield(key):
            hits[f"cache duds avoided for {func.__name__}"] += 1
        else:
            generator = func(*args, **kwargs)
            try:
                received = yield next(generator)
            except StopIteration:
                generator_yields_when_called_with[key] = False
            else:
                generator_yields_when_called_with[key] = True
                while True:
                    try:
                        received = yield generator.send(received)
                    except StopIteration:
                        break

    def has_yielded(key):
        return generator_yields_when_called_with.get(key, False)

    def may_yield(key):
        return generator_yields_when_called_with.get(key, True)

    def does_not_yield(key):
        return not may_yield(key)

    return wrapper
