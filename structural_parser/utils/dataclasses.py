import attrs
from delegatefn import delegate


@delegate(attrs.define)
def define(maybe_cls=None, **kwargs):
    kwargs.setdefault("frozen", True)
    if maybe_cls is None:
        return lambda cls: define(cls, **kwargs)

    attrs_ = {k: v if isinstance(v, tuple) else (v,) for k, v in kwargs.items()}
    return attrs.define(maybe_cls, **attrs_)


@delegate(attrs.field)
def field(**kwargs):
    return attrs.field(**kwargs)


def evolve(instance, **kwargs):
    return attrs.evolve(instance, **kwargs)
