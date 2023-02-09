from __future__ import annotations


def register(registry, key):
    def decorator(func):
        registry[key] = func
        return func

    return decorator
