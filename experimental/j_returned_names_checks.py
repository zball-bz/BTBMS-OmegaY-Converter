"""同一末头的每枚旧名在正份中整列恢复。"""

from collections import Counter

from . import j_branching_names_checks as cases
from . import j_returned_names as mod


def inputs(size, count):
    for t in cases.examples(size, count):
        h = t[-1][0][1]
        if len(h[0]) >= 3 and h[0][-1][1] == (((len(t), ()),) * 2,):
            yield t


def audit(size=2, count=4, indices=(1, 2, 4), reverse=True):
    c = Counter()
    for t in inputs(size, count):
        proof = mod.certify(t)
        c[proof.width] += 1
        for i in indices:
            g, a, b, d = proof.compare(i)
            assert a < b < d and mod.invert(g) == b
            if reverse:
                assert proof.predict(b) == g
    return dict(sorted(c.items()))


if __name__ == "__main__":
    print(audit())
