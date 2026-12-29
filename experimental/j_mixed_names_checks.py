"""混合首父及早名末段。运行 python3 -m experimental.j_mixed_names_checks。"""

from full import palette
from full.embedding import bt_standard

from . import j_mixed_names as names
from . import mixed_parents as parents
from .j_trees import price


def _columns(x, p, grade, width):
    for a in range(p + 1):
        for d in range(grade + 1):
            slot = (a, price(d, x) if d else ())
            yield (slot,)
            if width > 1:
                for rest in _columns(x, a, grade, width - 1):
                    if slot >= rest[0]:
                        yield (slot,) + rest


def upper(size=3, grade=3, width=2, slots=5):
    def visit(t, budget):
        if len(t) > size or not budget:
            return
        for c in _columns(len(t), len(t) - 1, grade, min(width, budget)):
            b = t + (c,)
            if not palette.standard(palette.encode(b)):
                continue
            if len(c[-1][1]) >= 2 and bt_standard(b):
                yield b
            yield from visit(b, budget - len(c))

    yield from visit(((),), slots)


def audit(**bounds):
    words = {}
    bases = 0
    for b in upper(**bounds):
        y = parents.invert(b)
        assert parents.predict(y) == b
        words[b] = y
        bases += 1
        d = len(b[-1][-1][1]) - 1
        for q in names._path(b):
            for levels in [(d,), (d, d)] + ([(d, 1)] if d > 1 else []):
                t = names._make(b, levels, q)
                if not bt_standard(t):
                    continue
                z = names.invert(t)
                assert names.predict(z) == t
                assert t not in words
                words[t] = z
    prev = ()
    for b in sorted(words):
        assert prev < words[b]
        prev = words[b]
    return bases, len(words) - bases


if __name__ == "__main__":
    print(audit())
