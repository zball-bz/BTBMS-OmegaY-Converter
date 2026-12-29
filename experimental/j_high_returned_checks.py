"""多次双宿主的截短支、真支和反读。"""

from math import inf

from full.embedding import bt_standard

from . import j_crossing_names_checks as samples
from . import j_high_returned as high
from . import j_high_witness as witness
from . import j_nested_names_checks as prefix
from . import j_open_trees as trees
from .j_exterior import _path


def examples(size=2, degree=4, count=2, grade=1):
    for t in prefix.heads(size, degree, False):
        x = len(t) - 1
        p, h = t[-1][0]
        k, q, _ = trees.key(x, h)
        if grade is not None and k != grade:
            continue
        path = tuple(r for r in _path(t) if r <= q)
        for n in range(2, count + 1):
            for fields in samples._headers(path, n):
                if fields[0][0] != q or fields[-1][1] != inf:
                    continue
                u = x + k
                rest = samples.mod.emit(u - 1, fields)[0][1:]
                body = h[:-1] + (((x, ()),) + rest,)
                item = t[:-1] + (((p, body),),)
                for d in range(2, degree + 1):
                    b = high._replace(item, high._delta(u, d))
                    if bt_standard(b):
                        yield b


def audit(size=2, degree=4, count=2, steps=(1, 2), reverse=True, grade=1):
    answers = {}
    total = direct = 0
    for t in examples(size, degree, count, grade):
        total += 1
        answers[t] = high.invert(t)
        proof = high.witness(t)
        if isinstance(proof, witness.Witness):
            direct += 1
        for n in steps:
            q, b, y, z, hi = proof.compare(n)
            assert y < z < hi and high.invert(q) == y and high.invert(b) == z
            answers[q] = y
            answers[b] = z
    prior = ()
    for t, y in sorted(answers.items()):
        assert prior < y
        if reverse:
            assert high.predict(y) == t
        prior = y
    return total, direct, len(answers)


if __name__ == "__main__":
    print(audit())
