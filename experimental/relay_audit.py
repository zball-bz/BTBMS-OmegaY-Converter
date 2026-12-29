"""混合次数反向稿的真表检查，含附高中的物理位置。"""

from __future__ import annotations

from collections import Counter
from random import Random

from full import weak_y as w
from low.native_bt import _prefix, _word, bt_step

from .diagonal import Point
from .relay_rows import Relay, locate_relay
from .strong_anchors import K


def inspect(b, q, n, stats):
    r = q.copies
    d = q.d

    def price(x, p):
        a = K(x, x)
        return (
            tuple(a * j for j in q.head)
            + (a * d + K(x, p), a * d)
            + tuple(a * j for j in q.inner)
        )

    def follow(f, i, x, z):
        at = i + 1
        while at < len(f):
            y = x + (at - i)
            expected = tuple((y - 1, h) for h in price(y, y - 1))
            if r:
                expected += ((z, K(y, y) * (d + 1)),)
            if f[at] != expected:
                return at - i - 1
            at += 1
        return at - i - 1

    def walk(f, prefix, layer):
        stack = list(prefix)
        for i, c in enumerate(f):
            x = len(stack)
            cap = tuple(K(x, x) * k for k in q.levels)
            word = ()
            hits = []
            for pos, (p, h) in enumerate(c):
                while word and word[-1] < h:
                    word = word[:-1]
                word += (h,)
                stats["slots"] += 1
                assert word <= cap
                if stack[p][0] == r:
                    maxpay = price(x, p)
                    stats["restricted"] += 1
                    assert word <= maxpay
                    if word == maxpay:
                        hits.append((pos, p))
            z = c[-1][0] if word == cap else -1
            depth = 1 + stack[z][0] if z >= 0 else 0
            assert depth <= r
            run = follow(f, i, x, z) if depth == r else None
            assert run is None or run <= n
            for pos, p in hits:
                if r:
                    if pos + 1 < len(c):
                        assert c[pos + 1][0] <= stack[p][1]
                    if pos + 2 != len(c) or z != stack[p][1] or z < 0:
                        continue
                else:
                    assert pos + 1 == len(c)
                assert run is not None and run < stack[p][2]
                stats["equal"] += 1
                stats["inner"] += int(bool(layer))
                stats["mixed"] += int(
                    c[: pos + 1] != tuple((p, h) for h in price(x, p))
                )
            stack.append((depth, z, run))
            for _, h in c:
                if h:
                    walk(h, stack, layer + 1)

    walk(b, [], 0)


def audit(reps=300, seed=3072):
    rng = Random(seed)
    stats = Counter()
    for _ in range(reps):
        d = rng.randrange(1, 5)
        q = Relay(
            tuple(
                sorted(
                    [rng.randrange(d + 1, 7) for i in range(rng.randrange(4))],
                    reverse=True,
                )
            )
            + (d + 1,),
            rng.randrange(5),
            tuple(
                sorted(
                    [rng.randrange(d + 1) for i in range(rng.randrange(1, 5))],
                    reverse=True,
                )
            ),
        )
        base = Point(q.levels, q.copies)
        if q.inner[-1]:
            variants = (q, Relay(q.levels, q.copies, q.inner, False))
        else:
            variants = (q,)
        for term in variants:
            for bt in (False, True):
                t = term.at(bt)
                assert locate_relay(bt, t, base) == (term, True)
                next_term = bt_step(t, 1) if bt else w.step(t, 2)
                prev, hit = locate_relay(bt, next_term, base)
                assert (
                    prev is None
                    or prev < term
                    and prev.at(bt) <= next_term
                    and (prev.at(bt) == next_term) == hit
                )
                stats["locate"] += 2
        n = rng.randrange(1, 7)
        b = bt_step(q.bt(), n)
        assert b == q.run(n)
        for j in range(35):
            if not b:
                break
            stats["tables"] += 1
            inspect(b, q, n, stats)
            b = bt_step(b, rng.choice([0, 0, 0, 1, 1, 2, 3]))
            size = len(tuple(_word(b)))
            if size > 1500:
                break
            if size > 170 or size > 10 and rng.random() < 0.12:
                b = _prefix(b, rng.randrange(max(2, size // 5), size))
    return stats


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))
