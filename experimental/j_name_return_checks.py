"""纯树后退回某个首父，再向下写一条短链。"""

from full.embedding import bt_standard

from . import j_mixed_names as names
from . import j_name_return as back
from .j_trees import price


def _tops(b, m):
    if not m:
        return
    x = len(b)
    for r in back._route(b, x - 1):
        t = b + (((r, price(2, x)),),)
        if bt_standard(t):
            yield t
            yield from _tops(t, m - 1)


def _finish(t, r, n):
    for _, z in back._choices(t, r):
        yield z
        if n > 1:
            yield from _finish(z, len(z) - 1, n - 1)


def examples(size=3, length=2):
    for b in _tops(((),), size):
        for q in names._path(b):
            t = names._make(b, (1,), q)
            if not bt_standard(t):
                continue
            yield t
            for r in back._route(b, len(b) - 1):
                yield from _finish(t, r, length)


def audit(size=3, length=2):
    words = {}
    for t in examples(size, length):
        y = back.invert(t)
        assert back.predict(y) == t
        words[t] = y
    p = ()
    for t in sorted(words):
        assert p < words[t]
        p = words[t]
    return len(words)


if __name__ == "__main__":
    print(audit())
