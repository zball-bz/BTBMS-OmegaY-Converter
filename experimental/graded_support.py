"""分层移位中每个双裸头的出口与实际递归支撑。见 graded_support.md。"""

from collections import Counter
from functools import lru_cache
from random import Random

from full import double_code as dc
from full import template_self as s
from full import template_weak as tw
from full.embedding import bt_standard
from low.native_bt import _word, bt_step, parse_bt, show_bt

from . import graded_letters as g
from . import graded_letters_caps as cap
from .graded_letters_caps import I, K
from .graded_letters_checks import corpus


def doubles(bt, nodes):
    """遍历所有被真正压名的双裸头，包括低片自身携带的新头。"""
    for tree in nodes:
        t = tree.tip
        if t == g.DELTA.kids[0].tip:
            continue
        if t.k % 2:
            for _, p in t.core[0]:
                yield from doubles(bt, p.kids)
            yield from doubles(bt, t.core[1])
        else:
            yield t
            for p in g.old.ops(bt).names(t.core):
                yield from doubles(bt, p.kids)
        yield from doubles(bt, tree.low.kids)


def shape(code, depth=0, *, exit_only=False):
    for c in code:
        if isinstance(c, tw.Weak):
            if c.name.kids:
                if exit_only:
                    yield depth, c.parent
                    yield depth, 0
                else:
                    yield depth, c.parent, "high"
            else:
                yield depth, c.parent, "ordinary", c.name.v
        else:
            for p, h in c:
                yield depth, p
                yield from shape(h, depth + 1, exit_only=exit_only)


def cut(t):
    out = []
    for v in shape(t.core[2:], exit_only=True):
        out.append(v)
        if v[1] == 0:
            break
    return tuple(out)


def prefix(x, y):
    return y[: len(x)] == x


def collect(t):
    a = g.bread(g._encode(t))
    if g._decode(g.bwrite(a)) != t:
        raise ArithmeticError("BT 物理列未能复原")
    return [(u, tuple(shape(u.core[2:])), cut(u)) for u in doubles(True, a)]


def cover(old, new, st):
    """任意新出口或者为空，或者是旧集合某一项的前缀，反向也要有见证。"""
    for tip, material, u in new:
        if material:
            st["nontrivial"] += 1
        if any(x.kids for x in tw.names(tip.core)):
            st["named"] += 1
        if not u:
            continue
        compared = [p for _, p, v in old if prefix(u, v)]
        if not compared:
            raise ArithmeticError(("新增出口", u, old))
        if not any(prefix(material, p) for p in compared):
            st["shape_changed"] += 1
    for _, _, v in old:
        if v and not any(prefix(v, u) for _, _, u in new):
            raise ArithmeticError(("丢失出口", v, new))


def canonical(bt, h):
    return s.rename(bt, h, {v: s.epsilon(bt, i) for i, v in enumerate(s.leaves(bt, h))})


@lru_cache(maxsize=4096)
def check_tip(bt, tip, m):
    d, names = g.old.pack(bt, tip, m)
    dc.least(bt, d)
    assert dc.tree(bt, d).head == d
    assert g.old.unroll(bt, d, tip.k, names, m) == tip
    return d, tuple(s.atoms(bt, d))


def check_calls(bt, h, tips, st):
    m = len(s.leaves(bt, h))
    assert canonical(bt, h) == h and s.stable(bt, h)
    for t in tips:
        d, calls = check_tip(bt, t, m)
        assert d < h, ("总头上界", bt, d, h)
        st["packed"] += 1
        for u in calls:
            small = canonical(bt, u)
            assert small <= u < h, ("子调用未下降", bt, h, d, u)
            st["calls"] += 1


def check(t, st, both=False):
    if any(c == ((0, ()),) or c == ((0, ()), (0, ())) for c in t):
        st["outside"] += 1
        return
    h = canonical(True, g._encode(t))
    if not s.stable(True, h):
        st["unstable"] += 1
        return
    t = g._decode(h)
    old = collect(t)
    names = set(tw.names(s.raw(True, h)))

    def visit(b):
        new = collect(b)
        cover(old, new, st)
        if names != set(tw.names(s.raw(True, g._encode(b)))):
            raise ArithmeticError("普通弱区的名字集合改变")
        st["phases"] += 1
        return new

    b = cap.outer(t, False)
    visit(b)
    b = ((),) + cap.top(b[1:], (cap.ROOT,), False)
    visit(b)
    b = cap.orders(b, False, branches=True, trace=lambda x, H, v: visit(v))
    b = ((),) + cap.low(b[1:], (cap.ROOT,), False)
    last = visit(b)
    check_calls(True, h, (tip for tip, _, _ in old + last), st)
    if both:
        x = g.get(True).head(h)
        assert g.get(False).head(x) == h
        check_calls(False, x, doubles(False, g.yread(x)), st)
        st["both"] += 1
    st["terms"] += 1


def example():
    t = parse_bt("(0)(1^(2,2))(1^(3,1),1^(3))(3^(4,3)(5,5,5)(6,3))")
    u = cap.inflate(t)
    a = max(collect(t), key=lambda r: len(r[2]))
    b = max(collect(u), key=lambda r: len(r[2]))
    assert a[1] != b[1] and a[2] == b[2]
    st = Counter()
    check(t, st, True)
    return t, u, st


def make(D=1, r=0, level=2, k=1, a=0, b=0, mid=0, after=0, bg=0, target=0):
    S = [(), ((0, K(1, 1) * D),)]
    for j in range(level - 2):
        S.append(((j + 1, K(j + 2, j + 2) * (a + 1)),))
    z = len(S)
    q = z - 1
    f = K(z, z) * r + K(z, q)
    ph = z + r + 1
    if k < 0:
        piece = ((ph, K(ph + 1, ph + 1) * (-k)),)
    else:
        piece = ((ph, ()),) * (k + 2)
    f += (piece,)
    v = ph + 1
    u = target
    key = K(v + 1, v + 1) * a
    if b == 1:
        key += I(v + 1)
    if b == 2:
        key += K(v + 1, u)
    if b == 3:
        key += K(v + 1, 0)
    mark = ((v, ()), (u, key))
    if b == 4:
        mark += ((u, ()),)
    if b == 5:
        mark = ((v, ()), (u, K(v + 1, u)), (u, ()))
    f += (mark,)
    for j in range(mid):
        y = v + 1 + j
        c = ((y, K(y + 1, y + 1) * bg),) + ((y, ()),) * (0 if bg else j + 2)
        f += (c,)
    if after:
        f += (piece,) * after
    return tuple(S) + (((q, f),),)


def cases(d, n, seed):
    rng = Random(seed)
    seen = set()
    for j in range(n):
        depth = rng.choice((2, 2, 3, 4))
        t = make(
            d,
            rng.randint(0, d),
            depth,
            rng.choice([-1, 0, 1, 2, 3]),
            rng.choice([0, 0, 0, 1, 2, 3]),
            rng.randrange(6),
            rng.randrange(4),
            rng.randrange(2),
            rng.choice([0, 1, 1, 2, 3]),
            rng.randrange(depth - 1),
        )
        if t in seen or not bt_standard(t):
            continue
        yield t
        seen.add(t)
        for k in range(1, 3):
            for v in (1, 2, 3):
                u = bt_step(t, v)
                if len(tuple(_word(u))) < 90 and u not in seen:
                    yield u
                    seen.add(u)
            t = bt_step(t, 1)


def audit(mode="inside", d=1, n=50, seed=71, limit=78, both=0):
    st = Counter()
    if mode == "pairs":
        previous = ()
        for t in sorted(
            {t for t in cases(d, n, seed) if len(tuple(_word(t))) <= limit}
        ):
            y = g.invert(t)
            assert previous < y and g.predict(y) == t, show_bt(t)
            previous = y
            st["pairs"] += 1
            st["max_y"] = max(st["max_y"], len(y))
        return st
    src = cases if mode == "inside" else corpus
    for t in src(d, n, seed):
        if not all(t[1:]) or len(tuple(_word(t))) > limit:
            continue
        try:
            check(t, st, both)
        except Exception:
            print("failed", show_bt(t), flush=True)
            raise
    return st


if __name__ == "__main__":
    import sys

    if len(sys.argv) == 1:
        t, u, st = example()
        print(show_bt(t), show_bt(u), st)
    else:
        print(audit(sys.argv[1], *map(int, sys.argv[2:])))
