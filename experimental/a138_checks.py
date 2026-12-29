"""检验全局开价的候选资格、末位类型、换侧与高参数。"""

from collections import Counter
from random import Random
from full import weak_y as wy, template_y_weak as yy
from full.template_natural_checks import anchors
from .alias138 import *
from . import terminal_type as t

HIGH = (4, 9, 21)


def earlier(N, seed=919):
    rng = Random(seed)
    yield HIGH
    roots = []
    for w in [
        (),
        (19,),
        (20,),
        (22,),
        (29,),
        (36,),
        (37,),
        (39,),
        (40,),
        (41,),
        (42,),
        (43,),
        (43, 90, 185),
    ]:
        h = (4, 9, 20) + w
        if s.py.internal((1, 2) + h):
            roots.append(h)
            roots.extend(
                h + (r,) for r in range(8, 2 * h[-1] + 2) if s.py.internal((1, 2) + h + (r,))
            )
    yield from roots
    for _ in range(N):
        h = rng.choice(roots)
        for i in range(rng.randrange(2, 14)):
            q = rng.choice(h[2:])
            z = h + (
                (q + rng.choice((0, 1, 3, 4, 5, 6, 7, 8, 9, 10)))
                if rng.randrange(3)
                else rng.randrange(8, 2 * h[-1] + 2),
            )
            if z < HIGH and s.py.internal(s.st.BASE + z):
                h = z
        yield h


def samples(N, seed=919):
    rng = Random(seed)
    yield Y1
    roots = []
    for w in [
        (),
        (21,),
        (23,),
        (33,),
        (39,),
        (45,),
        (46,),
        (47,),
        (48,),
        (48, 103),
        (19,),
        (20,),
        (22,),
        (29,),
        (36,),
        (37,),
        (39,),
        (40,),
        (41,),
        (42,),
        (43,),
        (43, 90, 185),
    ]:
        h = (4, 9, 21) + w
        if s.py.internal((1, 2) + h):
            roots.append(h)
            roots.extend(
                h + (r,) for r in range(8, 2 * h[-1] + 2) if s.py.internal((1, 2) + h + (r,))
            )
    yield from roots
    for _ in range(N):
        h = rng.choice(roots)
        for i in range(rng.randrange(2, 14)):
            q = rng.choice(h[2:])
            z = h + (
                (q + rng.choice((0, 1, 3, 4, 5, 6, 7, 8, 9, 10)))
                if rng.randrange(3)
                else rng.randrange(8, 2 * h[-1] + 2),
            )
            if z < Y1 and s.py.internal(s.st.BASE + z):
                h = z
        yield h


def inspect(bt, d, seen):
    for z in s.walk(dc.tree(bt, d)):
        x = t.letter(bt, z)
        y = t.via_lift(bt, z)
        assert x == y, (bt, z, x, y)
        seen["type"] += 1


def trial(N=6500, seed=758):
    rng = Random(seed)
    seen = Counter()
    tbl = anchors()
    tbl[dc.out(False, dc.decode(False, (Y1,)))] = dc.decode(True, (B1,))
    ys = sorted(tbl)
    inv = {z: y for y, z in tbl.items()}
    data = []
    for d in sorted(set(samples(N, seed)) | set(earlier(N // 2, seed))):
        table = wy.encode((1, 2) + d, check=False)
        real = wy.rows((1, 2) + d, check=False)
        assert d == Y1 or all(not r or r == real[j] for j, r in enumerate(rows(table))), d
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
