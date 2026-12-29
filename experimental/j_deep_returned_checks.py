"""从一层以上的多名末路，检验所有短表的提取与两种公式。"""

from collections import Counter
from math import inf

from . import j_crossing_names as names
from . import j_crossing_names_checks as source
from . import j_deep_returned as deep


def audit(size=2, count=4, indices=(1, 2), reverse=False):
    c = Counter()
    for t in source.examples(size, count):
        try:
            stack, kind = deep.route(t)
        except ValueError:
            continue
        if len(stack) < 2 or kind != inf:
            continue
        proof = deep.certify(t)
        for i in indices:
            g, _, y, _ = proof.compare(i)
            assert names.invert(g) == y
            if reverse:
                assert proof.predict(y) == g
        c[len(stack), proof.width] += 1
    return dict(sorted(c.items()))


if __name__ == "__main__":
    print(audit())
