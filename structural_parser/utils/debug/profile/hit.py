"""
Count the number of times a place in the code is hit.

```python
from structural_parser.utils.debug.profile.hit import hits


for i in range(10):
    hits["a"] += 1

print(hits["a"])
```

# `hits` is just a `defaultdict` of integers

```python
from collections import defaultdict


hits = defaultdict(Hit)
```
"""

from __future__ import annotations

import atexit
from collections import defaultdict

hits = defaultdict(lambda: 0)


def prettify_hits() -> None:
    print("Hits:")
    for key, value in hits.items():
        print(f"    {key}: {value}")


if __debug__:
    atexit.register(prettify_hits)
