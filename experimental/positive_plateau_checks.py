"""正次同额段，价格根的真延长可向前移入。"""

from collections import Counter
from random import Random

from experimental import positive_plateau as rp
from experimental.m_packets import cap
from experimental.right_plateau_checks import make
from full import grades as gr
from full import weak_y as w
from full.normal_y import normalize
from low.native_bt import reachable


def examples(count, m, d, rng):
    for k in range(count):
        W = (rng.randint(1, d),)
        if k % 3 == 0:
            W += (rng.randint(1, W[-1]),)
        seq = []
        for j in range(rng.randint(1, m)):
            seq += [W] * rng.randint(2, 3)
            if rng.randrange(3) == 1:
                if W[-1] or len(W) > 3:
                    seq += [W + (0,)] * 2
            if rng.randrange(3):
                W += (rng.randint(1, W[-1]),)
            else:
                W = (W[0] + 1,)
        seq += [W]
        T = make(seq, rng, k % 2)
        yield T, None, 0
        D = T[0][0][0] - 1
        yield T, D, rng.choice((0, D))


def verify(t, s):
    old = t.raw()
    C = w.encode(old, check=False)
    markers = []
    for x, col in enumerate(C):
        j = w.bad_root(col)
        if j < 0 or not w.degree(col[j]):
            continue
        q = w.root(col[j])
        if t.inner and q < 5:
            continue
        if q != j:
            markers.append((q, j, col[j]))
    assert markers
    y = w.step(old, 5, check=False)
    A, L = w.packed(y, check=False)
    last = len(y) - 1
    for root, j, H in markers:
        d = w.degree(H)
        assert A[last][root] >= H and A[last][j] >= H, (t, old, y, root, j, H, A[last])
        # 同段最早一位作控制，保留晚于工作根的原位模式。
        cut = w.encode(cap(y, root, H, 1)[: len(y)], check=False)
        assert cut[:-1] == A[:-1]
        mode = w.extend(H, j, d - 1)
        assert L[j].floor(mode) == mode and cut[-1][j] >= mode
        s["shifted_root"] += 1
        # 内部控制的低价离开，早头的完整 Q 仍由新缝抄回。
        seam = w.encode(cap(y, j, H, 1)[: len(y)], check=False)
        assert seam[-1][:j] == A[j] and seam[-1][root] >= H
        s["full"] += 1
        for u in range(j + 1, last):
            if A[u][root] < H or A[last][u] < H:
                continue
            h = w.extend(H, u, d - 1)
            assert seam[-1][u] >= h
            s["late"] += 1


def test(count=34, m=2, d=2, steps=12, seed=296562):
    rng = Random(seed)
    s = Counter()
    seen = {}
    for T, D, a in examples(count, m, d, rng):
        try:
            o = rp.Right(T, D, a)
        except ValueError:
            s["filtered"] += 1
            continue
        y, b = o.y(), o.bt()
        assert rp.translate(y) == b and rp.translate(b, True) == y
        if max(y) < 10**7:
            assert normalize(o.raw()) == y
            s["normalized"] += 1
        s["terms"] += 1
        s["open"] += int(o.inner)
        if y in seen:
            assert seen[y] == b
        seen[y] = b
        verify(o, s)
        n = rng.randrange(3)
        cert = max(y) < 10**6 and len(y) < 20
        f = o.branch(n, check=cert)
        if o.inner:
            assert f.real() == w.step(o.raw(), n, check=False)
            if cert:
                assert reachable(b, gr.decode(f.B))
        else:
            assert f.y == w.step(y, n)
            if cert:
                assert reachable(b, f.b)
        s["cert"] += int(cert)
        f.check()
        for j in range(steps):
            if not f.y:
                break
            val = f.real() if o.inner else f.y
            i = rng.choice((0, 0, 0, 1, 2)) if len(val) < 25 and max(val) < 10**6 else 0
            if o.inner:
                f, kind = f.move(i, check=j == 0 and cert)
            else:
                f = f.step(i)
            s["moves"] += 1
    assert [seen[y] for y in sorted(seen)] == sorted(set(seen.values()))
    print(dict(s), flush=True)


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))
