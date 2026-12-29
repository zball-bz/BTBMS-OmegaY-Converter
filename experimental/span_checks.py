"""检验全局开价的候选资格、末位类型、换侧与高参数。"""

from collections import Counter
from random import Random
from full import weak_y as wy, template_y_weak as yy
from full.template_natural_checks import anchors
from .span import *
from . import terminal_type as t

HIGH = (4, 9, 15)
from .pulse_checks import samples as earlier


def samples(N, seed=919):
    rng = Random(seed)
    yield Y1
    roots = []
    for u in (15, 16, 17, 18, 19):
        for tail in [
            (),
            (8,),
            (9,),
            (9, 13),
            (9, 14, 17),
            (13,),
            (14,),
            (14, 17),
            (15,),
            (17,),
            (18,),
            (19,),
            (20,),
            (23,),
            (24,),
            (25,),
            (26,),
            (27,),
            (28,),
            (28, 42),
            (28, 24),
        ]:
            h = (4, 9, u) + tail
            if s.py.internal((1, 2) + h):
                roots.append(h)
                roots.extend(
                    h + (r,) for r in range(8, 2 * h[-1] + 2) if s.py.internal((1, 2) + h + (r,))
                )
    for pre in [(4, 9, 14, 17), (4, 9, 14, 18), (4, 9, 14, 19)]:
        for tail in [
            (),
            (8,),
            (9,),
            (13,),
            (13, 9),
            (14,),
            (14, 17),
            (14, 13),
            (14, 14),
            (15,),
            (18,),
            (19,),
            (23,),
            (24,),
            (27,),
        ]:
            h = pre + tail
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


def trial(N=8400, seed=701):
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
