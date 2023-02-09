from __future__ import annotations

from typing import Annotated


def annotate(hint, annotation):
    return Annotated[hint, annotation]


def get_annotations(hint):
    return getattr(hint, "__metadata__", ())
