"""实际低额比较可以在先序的中间同时失败，两个完整阶段仍各自保持。"""

from collections import Counter

from experimental import graded_static as g
from experimental.physical_reverse_checks import scan
from full.embedding import bt_standard

if __package__:
    from .outer_bt_examples import I, audit_table, bare, key
else:
    from outer_bt_examples import I, audit_table, bare, key


def pure(z, d):
    return (bare(z, z),) * d


def packet(z, d, mode):
    return pure(z, d + 1) if mode else pure(z, d) + (bare(z),)


def base(d, m, n, mode, closed):
    f = I + (((0, pure(1, d + 2)),), ((0, pure(2, d)),))

    def arm(stem):
        out = ()
        for j in range(1 if closed else m, m + 1):
            z = len(stem) + len(out)
            out += (((z - 1, packet(z, d, mode)),) * j,)
        return out

    f += arm(f)
    for b in (2, 1):
        for _ in range(n):
            z = len(f)
            f += (bare(*([2] * b)) + ((0, pure(z, d)),),)
            f += arm(f)
    return f


def report(t):
    source = key(t[3:], 2)
    result = Counter()
    for z in range(3, len(t)):
        c = t[z]
        if c[0] != (2, ()):
            continue
        end = next((j for j in range(z + 1, len(t)) if t[j][0][0] <= 2), len(t))
        body = key(t[z + 1 : end], z)
        assert key((c[len(c) - 1 :],), z) == key((t[2],), 2)
        if body > source:
            result[len(c) - 1] += 1
        else:
            assert body < source
    return result


def check(d, m, n, mode):
    old = base(d, m, n, mode, False)
    moved = base(d, m, n, mode, True)
    audit_table(old)
    assert bt_standard(old) and not report(old) and not report(moved)
    top = g.wave(old, None, False)
    assert top == (moved if mode else old)
    assert g.post(top) == moved
    assert g.post(moved, True) == top
    assert g.wave(top, None, True) == old
    scan(moved, Counter())
    if mode:
        mid = g.top_step(old, 2, 2, False)
        pending = moved
        for root in reversed(range(3, len(moved))):
            pending = g.top_step(pending, root, root, True)
        assert report(pending) == Counter({1: n, 2: n})
    else:
        mid = g.local_pass(old, 2, g.paths(old[1:3], g.names.ROOT), False)
    assert report(mid) == Counter({1: n, 2: n})
    return report(mid)


def run():
    total = Counter()
    for mode in (True, False):
        for d, m, n in [(1, 2, 1), (2, 4, 2), (3, 6, 3), (4, 9, 7)]:
            total.update(check(d, m, n, mode))
    return total


if __name__ == "__main__":
    print(run())
