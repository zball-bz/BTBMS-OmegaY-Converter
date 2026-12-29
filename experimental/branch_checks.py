"""检验全局开价的候选资格、末位类型、换侧与高参数。"""

from collections import Counter
from random import Random
from full import weak_y as wy, template_y_weak as yy
from full.template_natural_checks import anchors
from .branch import *
from . import terminal_type as t

HIGH = op.EY + (10,)


def earlier(N, seed=4529):
    rng = Random(seed)
    yield HIGH
    roots = []
    for k in range(1, 5):
        pre = (4,) + (9, 14, 17) * k
        for suffix in [
            (8,),
            (8,) + (17, 26, 31) * k + (16,),
            (8,) + (17, 26, 31) * k + (17,),
            (9,),
            (9, 14),
            (9, 13),
            (9, 14, 13),
            (9, 13, 25),
            (9, 13, 25, 37),
            (9, 13, 25, 37, 44),
            (9, 14, 15),
            (9, 14, 14, 14),
            (9, 14, 15, 15, 15),
        ]:
            roots.append(pre + suffix)
            roots.extend(pre + suffix + (t,) for t in range(max(8, suffix[-1]), 2 * suffix[-1] + 2))
    roots = [h for h in roots if s.py.internal((1, 2) + h)]
    yield from roots
    for _ in range(N):
        h = rng.choice(roots)
        for i in range(rng.randrange(2, 14)):
            if rng.randrange(5):
                k = min(300, 2 * h[-1] + 12)
                z = (
                    h + (rng.choice(h[4:]) + rng.choice((0, 1, 3, 4, 5, 6, 7, 8, 9, 10)),)
                    if rng.randrange(3)
                    else h + (rng.randrange(5, k + 1),)
                )
            else:
                z = h + (rng.choice(h) + 1,) * rng.randrange(1, 3)
            if z < HIGH and s.py.internal(s.st.BASE + z):
                h = z
        yield h


def samples(N, seed=4529):
    rng = Random(seed)
    yield Y1
    roots = []
    for pre in [
        op.EY + (10,),
        op.EY + (12,),
        op.EY + (12, 18, 24, 28),
        op.EY + (12, 12),
        op.EY + (12, 9, 14, 17, 12),
        op.EY + (12, 8, 17, 26, 31, 22),
        op.EY + (12, 8, 17, 26, 31, 21),
        op.EY + (12, 8, 17, 26, 31, 20),
        op.EY + (10, 11, 12, 8, 17, 26, 31, 18),
    ]:
        roots.append(pre)
        roots.extend(pre + (t,) for t in range(8, 2 * pre[-1] + 2))
    roots = [h for h in roots if s.py.internal((1, 2) + h)]
    yield from roots
    for _ in range(N):
        h = rng.choice(roots)
        for i in range(rng.randrange(2, 14)):
            if rng.randrange(5):
                k = min(300, 2 * h[-1] + 12)
                z = (
                    h + (rng.choice(h[4:]) + rng.choice((0, 1, 3, 4, 5, 6, 7, 8, 9, 10)),)
                    if rng.randrange(3)
                    else h + (rng.randrange(5, k + 1),)
                )
            else:
                z = h + (rng.choice(h) + 1,) * rng.randrange(1, 3)
            if z < Y1 and s.py.internal(s.st.BASE + z):
                h = z
        yield h


def inspect(bt, d, seen):
    for z in s.walk(dc.tree(bt, d)):
        x = t.letter(bt, z)
        y = t.via_lift(bt, z)
        assert x == y, (bt, z, x, y)
        seen["type"] += 1


def trial(N=4900, seed=839):
    rng = Random(seed)
    seen = Counter()
    tbl = anchors()
    tbl[dc.out(False, dc.decode(False, (Y1,)))] = dc.decode(True, (B1,))
    ys = sorted(tbl)
    inv = {z: y for y, z in tbl.items()}
    data = []
    for d in sorted(set(samples(N, seed)) | set(earlier(N // 2, seed))):
        src = s.leaves(False, d)
        z = s.rename(False, d, {v: s.epsilon(False, i) for i, v in enumerate(src)})
        try:
            b = translate(z)
        except Exception:
            print("FAIL", z, flush=True)
            raise
        try:
            assert translate(b, True) == z, (z, b)
        except Exception:
            print("FAILBT", z, b, flush=True)
            raise
        x = t.letter(False, z)
        if x not in (None, "*"):
            x = s.epsilon(True, s.index(False, x))
        assert t.letter(True, b) == x, (z, b, t.letter(False, z), t.letter(True, b))
        inspect(False, z, seen)
        inspect(True, b, seen)
        if z <= HIGH:
            seen["early"] += 1
        elif s.stable(False, dc.tree(False, z).head):
            seen["stable"] += 1
        else:
            seen["new"] += 1
        g = yy.code(s.st.BASE + z, check=False)
        lab = set(yy.names(g))
        if lab:
            m = {v: k for v, k in zip(sorted(lab), sorted(rng.sample(ys, len(lab))))}
            t2 = yy.build(g, m)[2:]
            b2 = translate(t2, False, tbl.__getitem__)
            assert translate(b2, True, inv.__getitem__) == t2
            ok = dc.admissible(False, (t2,))
            assert ok == dc.admissible(True, (b2,))
            seen["ok" if ok else "blocked"] += 1
        data.append((z, b))
        seen["total"] += 1
    data = sorted(set(data))
    assert [b for _, b in data] == sorted({b for _, b in data})
    return seen


if __name__ == "__main__":
    print(trial())
