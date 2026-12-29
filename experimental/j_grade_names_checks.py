"""混合正次树、高次早名与无名末列的双向合并核对。"""

from . import j_grade_caps_checks as old
from . import j_grade_names as names
from .j_exterior import _path


def audit(size=4, grade=4, length=2):
    data = []
    for kind, b in old.examples(size, grade, length):
        data.append((b, kind))
        if kind == 0:
            d = len(b[-1][0][1])
            if d >= 2 and all(len(c[0][1]) >= d for c in b[1:]):
                for q in _path(b):
                    for n in range(2):
                        data.append((names._target(b, n, q), 4))
    more = []
    for b, kind in data:
        if kind:
            continue
        highest = len(b[-1][0][1]) - 1
        if highest < 2 or any(len(c[0][1]) <= highest for c in b[1:]):
            continue
        for d in range(1, highest):
            for prev in ((highest,), (highest, highest)):
                for n in (0, 1):
                    for q in _path(b):
                        more.append((names._target(b, n, q, prev, d), 5))
    data.extend(more)
    counts = [0] * 6
    prev = ()
    for b, kind in sorted(data):
        y = names.invert(b)
        assert prev < y and names.predict(y) == b, (b, y, prev)
        counts[kind] += 1
        prev = y
    return tuple(counts)


if __name__ == "__main__":
    print(audit())
