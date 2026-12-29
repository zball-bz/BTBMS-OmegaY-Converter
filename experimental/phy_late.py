"""首欠额连续增大而仍被同一项实际覆盖，所有物理中间表直接计算。"""

from collections import Counter

from experimental import graded_letters_caps as caps
from experimental import graded_static as g
from experimental.physical_horizons import visit as clocks
from experimental.physical_image import inverse
from experimental.physical_low_image import recover
from experimental.physical_reverse_checks import cells, returns, scan
from experimental.physical_top_width import visit as width
from full.embedding import bt_standard
from low.native_bt import _word

if __package__:
    from .outer_bt_examples import I, audit_table, bare, shift
else:
    from outer_bt_examples import I, audit_table, bare, shift


def L(z, d):
    return (bare(z, z),) * d


def H(z, p, d):
    return L(z, d) + (bare(z, p, p),)


def K(z, p, d):
    return L(z, d) + (bare(z, p),)


def head(k, d):
    return tuple(((u - 1, L(u, d + 2)),) for u in range(1, k + 2))


def row(k, d, z, i, u):
    return tuple((u if j < i else k + 1 - j, H(z, k + 1 - j, d)) for j in range(k)) + (
        (1, L(z, d + 1)),
        (0, L(z, d + 2)),
    )


def chain(k, d=0, top=False, low=False):
    assert k >= 1 and d >= 0 and (not low or top)
    f = I + head(k, d)
    old = k + 2
    for i in range(k + 1 if top else 1):
        z = len(f)
        f += (row(k, d, z, i, z - 1),)
        if low and i:
            f += (bare(z) + row(k, d, z + 1, i, z - 1),)
    z = len(f)
    return f + (((z - 1, K(z, old, d)),),)


def direct(k, d, low=False):
    """两道保护门 s>t 完成时的两张整表。"""
    raw = chain(k, d, True, low)
    start = I + head(k, d)
    x = k + 2
    common = start + (((x - 1, K(x, 0, d)),),)
    r = len(common)
    price = ((0, L(r, d + 1)),)
    once = common + (price,) + shift(raw[1:], r)
    cut = common + (price,) + shift(head(k, d) + (((x - 1, H(x, x - 1, d)),),), r)
    twice = cut + (bare(0, 0, 0),) + shift(once[1:], len(cut))
    return once, twice


def inspect(k, d, checksize=True):
    b = chain(k, d)
    w = chain(k, d, True)
    once, u = direct(k, d)
    t = direct(k, d, True)[1]
    results = Counter()
    audit_table(b)
    assert bt_standard(b)
    assert g.wave(b, None, False) == w
    assert g.wave(w, None, True) == b
    assert [len(v) for v in (b, w, once, u, t)] == [
        k + 4,
        2 * k + 4,
        3 * k + 7,
        5 * k + 13,
        6 * k + 13,
    ]
    Q = (caps.L(d + 1),)
    root_k = 1
    for z, S in cells(w):
        if k + 2 <= z.x <= 2 * k + 2 and len(z.c) == k + 2:
            i = z.x - k - 2
            assert i >= 0
            matched = [
                (x.x, j, late, needed)
                for x, R, j, late, needed in returns(z, S)
                if x.x == root_k and R == Q
            ]
            assert matched in ([], [(1, k, False, True)])
            if not matched:
                continue
            results["same early Q"] += 1
            assert z.cum[k] == Q and z.cum[-1] == (caps.L(d + 2),)
            if i < k:
                assert z.mark and z.mark[1] == z.cum[i] and z.cum[i] < Q
                assert len(z.mark[2]) == k + 1 - i
            else:
                assert not z.mark
    assert results["same early Q"] == k + 1
    scan(w, Counter(), "top")
    e = []
    post = g.post(w, False, lambda old, i, q, s, new, *_: e.append((q, s, new)))
    assert post == u
    assert e == [(0, Q, once), (0, ((),) * 3, u)]
    rev = []
    assert g.post(u, True, lambda old, i, q, s, new, *_: rev.append((q, s, new))) == w
    assert rev == [(0, ((),) * 3, once), (0, Q, w)]
    assert g.low(u[1:]) == t[1:] and recover(t) == u
    assert inverse(u) == b and g.inflate(b) == t and g.deflate(t) == b
    pay = 2 * d + 5
    high = pay - 1
    early = pay - 2
    total = 4 + high + 5 * early + (k + 1) * (5 * pay + k * high + early)
    assert len(tuple(_word(u))) == total
    assert len(tuple(_word(t))) == total + k * (1 + k * high + early + pay)
    if checksize:
        status = Counter()
        width(w, status)
        assert status["lower_early_moved"] == k and status["equal_width"] == k
        frozen = Counter()
        assert clocks(u, frozen, strict=True) == w
        assert frozen["prior"] == k * k + k + 1
        results["crossed early"] += k
        results["equal length"] += k
        results["different frozen time"] += frozen["prior"]
    results["positions"] += len(t)
    return results


def run():
    stats = Counter()
    for k, d in ((1, 0), (2, 1), (3, 2), (5, 0), (8, 3), (14, 1)):
        stats.update(inspect(k, d))
    return stats


if __name__ == "__main__":
    print(run())
