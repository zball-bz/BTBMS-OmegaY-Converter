"""在有限点数以内枚举合法的单槽树。"""

from full.embedding import bt_standard

from . import j_single_trees as trees


def examples(size):
    def visit(t, m):
        if not m:
            return
        for z in trees._choices(t):
            if bt_standard(z):
                yield z
                yield from visit(z, m - 1)

    yield from visit(((),), size)


def audit(size=4):
    terms = {}
    for t in examples(size):
        y = trees.invert(t)
        assert trees.predict(y) == t
        terms[t] = y
    prior = ()
    for t in sorted(terms):
        assert prior < terms[t]
        prior = terms[t]
    return len(terms)


if __name__ == "__main__":
    print(audit())
