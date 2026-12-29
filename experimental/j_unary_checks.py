"""单链统一价表小范围的两向独立读回和合并严格次序。"""

from full.embedding import bt_standard

from . import j_unary as unary


def _walk(t, n, D):
    if not n:
        return
    for k in unary._fees(len(t), D):
        u = unary._append(t, k)
        if bt_standard(u):
            yield u
            yield from _walk(u, n - 1, D)


def audit(size=3, degree=3):
    words = {}
    for t in _walk(((),), size, degree):
        y = unary.invert(t)
        assert unary.predict(y) == t
        words[t] = y
    prior = ()
    for t in sorted(words):
        assert prior < words[t]
        prior = words[t]
    return len(words)


if __name__ == "__main__":
    print(audit())
