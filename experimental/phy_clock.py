"""先序最高档的一串新列，真实欠额和纯额同时达到各自界。"""

from collections import Counter

from experimental import graded_static as g
from full.embedding import bt_standard

if __package__:
    from .outer_bt_examples import I, audit_table, bare
else:
    from outer_bt_examples import I, audit_table, bare


def pure(z, d=1):
    return (bare(z, z),) * d


def row(z, m):
    return ((0, (bare(z, 0, 0),)),) + bare(*([0] * (m - 1)))


def final(z, m):
    return ((z - 1, pure(z)),) * m


def seed(m, r):
    assert m >= 3 and r >= 1
    t = I + (((0, pure(1, 2)),),)
    for _ in range(r):
        z = len(t)
        t += (row(z, m), final(z + 1, m))
    return t


def bars(m, r):
    t = I + (((0, pure(1, 2)),),)
    for _ in range(r):
        t += (row(len(t), m),)
        for j in range(1, m + 1):
            z = len(t)
            t += (
                ((z - 1, (bare(z, 0, 0),)),)
                + bare(*([z - 1] * (j - 1) + [0] * (m - j))),
            )
        for j in range(1, m + 1):
            t += (final(len(t), j),)
    return t


def check(m, r):
    t = seed(m, r)
    out = bars(m, r)
    assert len(t) == 2 + 2 * r and len(out) == 2 + (2 * m + 1) * r
    audit_table(t)
    assert bt_standard(t)
    assert g.wave(t, None, False) == out
    assert g.wave(out, None, True) == t
    data = Counter()
    for i in range(r):
        start = 2 + i * (2 * m + 1)
        for x in range(start, start + m):
            entry = g.line(out[x], x)
            assert entry.mark and len(entry.mark[2]) == m - 1 - (x - start)
            data["debt"] += 1
        for x in range(start + m, start + 2 * m - 1):
            entry = g.line(out[x], x)
            assert entry.open
            u, k = g.g.pure_top(out, x, x, entry), x - (start + m) + 1
            assert u == (g.g.L(1),) * k
            data["pure"] += 1
    return data


def run():
    result = Counter()
    for m, r in [(3, 1), (3, 3), (4, 2), (8, 4), (10, 2), (17, 1)]:
        result.update(check(m, r))
    result.update(check(40, 4))
    return result


if __name__ == "__main__":
    print(run())
