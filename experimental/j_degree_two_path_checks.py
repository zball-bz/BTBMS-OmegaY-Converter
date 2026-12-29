"""按长度枚举二次及以下的所有标准单链。"""

from full.embedding import bt_standard

from . import j_degree_two_path as words


def examples(size):
    def visit(t, m):
        if not m:
            return
        for s in (*range(-2, len(t) + 1), words.J2):
            u = words._append(t, s)
            if bt_standard(u):
                yield u
                yield from visit(u, m - 1)

    yield from visit(((),), size)


def audit(size=4):
    pairs = {}
    for t in examples(size):
        y = words.invert(t)
        assert words.predict(y) == t
        pairs[t] = y
    prior = ()
    for t in sorted(pairs):
        assert prior < pairs[t]
        prior = pairs[t]
    return len(pairs)


if __name__ == "__main__":
    print(audit())
