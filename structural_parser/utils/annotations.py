from typing import Annotated, get_type_hints


def annotate(hint, annotation):
    return Annotated[hint, annotation]


def get_annotations(hint):
    return getattr(hint, "__metadata__", ())