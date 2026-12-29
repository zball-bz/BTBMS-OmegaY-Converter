"""只保留严格记录和底祖先位置，所有延迟末款都处理完以后再读 Y 数。"""

from __future__ import annotations

import sys
from collections import Counter
from dataclasses import dataclass

from full import grade_order_y as ry
from full import weak_y as w

from . import graded_letters as g


@dataclass(frozen=True, slots=True, order=True)
class Key:
    parent: int
    last: tuple
    more: bool


@dataclass(frozen=True, slots=True)
class Future:
    first: Key
    issue: tuple | None


class Presence:
    """grant 的早格只保留是否活动。这里的 L 是占位，所有有要求的早格都能用它。"""

    def floor(self, h):
        if not h:
            raise ValueError("只在真实付款时登记")
        return g.L


class Skeleton(list):
    """保留每个实位的非空性及所有严格记录。整列的非记录格无须直接可解。"""

    def __init__(self, rows=()):
        super().__init__(rows)
        self.axes = {2: (g.L, g.B)}
        self.fees = {2: (g.UNIT, g.UNIT)}
        self.holders = {}
        self.shared = {}
        self.primary = {}
        self.signal = {}
        self.profs = []

    def flush(self):
        while len(self.profs) < len(self):
            self.profs.append(Presence())


def provisional(trees):
    a = Skeleton(((), (g.L,), (g.L, g.B)))
    for tree in trees:
        g.put_y(a, 2, (2,), tree)
    return a


def first(a, j):
    f = ry.records(a[j])
    if not f:
        raise ValueError("相对头内部出现空列")
    p, h = f[0]
    key = Key(p, h, len(f) > 1)
    issue = None
    if j in a.shared:
        q, G, k = a.shared[j]
        issue = q, (G,), k < len(a) and bool(a[k][j])
    elif j in a.primary:
        q, d, k = a.primary[j]
        issue = q, d[:1], len(d) > 1 or (k < len(a) and bool(a[k][j]))
    return Future(key, issue)


def renumber(h, idx):
    return tuple((f, idx[p] if not f else p, d) for f, p, d in h)


def enter(a, j, q, H, c, path, related):
    b = Skeleton(a[: j + 1])
    b.axes = {p: v for p, v in a.axes.items() if p <= j}
    b.fees = {p: v for p, v in a.fees.items() if p <= j}
    b.holders = {p: v for p, v in a.holders.items() if p <= j}
    if related:
        g.emit_shared(b, q, H, c[0], path)
    else:
        b.append(tuple(g.L if h else () for h in b[q]) + (H,) + ((),) * (j - q))
        g.private(b, j + 1, q, c, path)
    return b


def record_write(trees, stats=None):
    """输入给定注册名次的有序 Y 收费树，输出从 1,2,4 起的严格记录。"""
    st = Counter() if stats is None else stats
    out = []

    def walk(a, idx, future=None, depth=0):
        start = len(idx)
        st["depth"] = max(st["depth"], depth)
        for j in range(start, len(a)):
            c = ry.records(a[j])
            out.append(tuple((idx[p], renumber(h, idx)) for p, h in c))
            idx.append(len(out) - 1)
            if j not in a.signal:
                continue
            q, amount, path = a.signal[j]
            low = a.axes[j][-1]
            d, u = g.split(amount[0])
            if len(amount) != 1 or u == g.EMPTY or q != w.root(low):
                raise ValueError("末低位正价非法")
            H = g.high_event(low, d + 1)
            nxt = first(a, j + 1) if j + 1 < len(a) else future
            limit = Key(q, H, False)
            st["signals"] += 1
            if nxt is not None and (
                nxt.first > limit
                or (nxt.first == limit and nxt.issue == (q, amount, True))
            ):
                st["reuse" if nxt.first == limit else "higher"] += 1
                continue
            st["extra"] += 1
            b = enter(a, j, q, H, amount, path, len(low) > 2)
            walk(b, idx[:], nxt, depth + 1)

    walk(provisional(trees), [])
    return tuple(out)


def write(trees, *, check=True):
    t = record_write(trees)
    y = ry.restore(t, check=check)
    if check and ry.encode(y, check=False) != t:
        raise ValueError("反读的严格记录不符")
    return y[2:]


def compare(trees, st):
    h = g.ywrite(trees)
    a = record_write(trees, st)
    assert a == ry.encode((1, 2) + h, check=False), ("records", h, a)
    assert write(trees) == h
    st["tests"] += 1


def heads(d=10, n=1500, seed=681):
    from .graded_gate import samples
    from .graded_support import canonical

    st = Counter()
    for h in samples(d, n, seed):
        try:
            h = canonical(False, h)
            compare(g.yread(h), st)
        except Exception:
            print("bad", h, flush=True)
            raise
    return st


def nested(depth=5, limit=7500):
    from full import double_code as dc
    from full import template_self as sf

    from .graded_seam_audit import families

    st = Counter()
    seen = set()
    for h in families(depth):
        if h in seen:
            continue
        seen.add(h)
        if not sf.stable(False, h):
            continue
        try:
            dc.least(False, h)
        except ValueError:
            continue
        if dc.tree(False, h).head != h:
            continue
        try:
            compare(g.yread(h), st)
        except Exception:
            print("bad", h, flush=True)
            raise
        if st["tests"] >= limit:
            break
    return st


if __name__ == "__main__":
    cmd, *args = sys.argv[1:]
    print({"heads": heads, "nested": nested}[cmd](*map(int, args)))
