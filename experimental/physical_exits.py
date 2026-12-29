"""直接从实父与内价计算每一相同实余列的后体界，含非直接、晚名、转空。"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from collections import Counter
from typing import NamedTuple

from full import template_self as ts
from low.native_bt import _key, _word, show_bt

from . import graded_gate, graded_support
from . import graded_letters as main
from . import graded_letters_caps as c
from . import graded_preledger as pl
from . import graded_static as ph
from . import pulse_caps as p


class Node(NamedTuple):
    x: int
    tree: tuple
    cum: tuple
    tail: tuple
    active: bool

    @property
    def raw(self):
        return self.tree[0]

    def after(self, s):
        return bisect_right(self.cum, s)

    def body(self):
        return _key(self.tree[1:], self.x)


def pairs(t, stack=(), *, extra=False):
    """核严格实问。extra 也取沿 ≥Q 路径被跨过的同出口。"""
    for i, col in enumerate(t):
        q = len(stack)
        active = not q or next(
            (stack[u].active for j, (u, h) in enumerate(col) if j == 2 or h), False
        )
        z = Node(
            q,
            t[i : ph._end(t, i + 1, q)],
            tuple(p.weights(col, q)),
            c.data(col, q),
            active,
        )
        for j, ((payer, _), s) in enumerate(zip(col, z.cum)):
            dest = col[j + 1][0] if j + 1 < len(col) else -1
            if dest == payer:
                continue
            if dest > payer:
                raise ValueError(("parent order", q, j))
            x = stack[payer]
            while True:
                k = x.after(s)
                u = x.raw[k][0] if k < len(x.raw) else -1
                if u == dest:
                    break
                if u < dest:
                    raise ValueError(("missing", x.x, q, j, dest, u))
                x = stack[u]
            a = z.tail[j + 1 :]
            b = x.tail[k:]
            if a > b:
                raise ArithmeticError(("billing", q, x.x, s, a, b))
            if a == b:
                yield x, z, j, s, stack
            if not extra or s <= p.BASE:
                continue
            # 路径允许等额，未读串仍然在 X 上删掉所有累计不高于 s 的槽。
            i0 = payer
            main_seen = False
            while i0 > dest:
                w = stack[i0]
                if i0 == x.x:
                    main_seen = True
                b = w.tail[w.after(s) :]
                if a > b:
                    raise ArithmeticError(("weak billing", q, i0, s, a, b))
                if a == b and i0 != x.x:
                    yield w, z, j, s, stack
                m = bisect_left(w.cum, s)
                i0 = w.raw[m][0] if m < len(w.raw) else -1
            assert main_seen and i0 == dest
        stack += (z,)
        for _, h in col:
            if h:
                yield from pairs(h, stack, extra=extra)


def kind(x, z, s):
    if not x.x and s <= p.BASE:
        return "leaf"
    if not x.active or not z.active:
        return "private"
    if s <= p.BASE:
        return "low"
    q = x.x
    if any(not c.earlier(a, q) for a in s):
        return "late"
    r = ph.line(x.raw, q)
    if r.mark and r.mark[1] == s:
        return "cap"
    if not r.mark and c.pure_top(x.tree, 0, q, r) == s:
        return "pure"
    if ph.port(x.raw, q, s) is None:
        return "paid" if s in x.cum else "gap"
    return "open"


def inspect(t, stage, st):
    """native 为已实现早名的输入。top 与 post 允许不同种类的未复原口。"""
    for x, z, j, s, S in pairs(t, extra=True):
        if len(z.tree) == 1:
            continue
        which = kind(x, z, s)
        case = (
            "direct"
            if z.raw[0][0] == x.x
            else "indirect"
            if z.raw[j][0] == x.x
            else "via"
        )
        if s > p.BASE:
            first = z
            while first.raw[0][0] > x.x:
                first = S[first.raw[0][0]]
            assert first.raw[0][0] == x.x
            fee = p._force(first.raw, x.x, first.x)
            assert fee >= s
            if fee == s and case == "via":
                st[stage + " equal edge"] += 1
            assert x.active == z.active
            if s in x.cum:
                st[stage + " actual"] += 1
            if j + 1 < len(z.raw):
                st[stage + " nonempty suffix"] += 1
            else:
                st[stage + " end"] += 1
        else:
            fee = None
        key = stage + " " + which
        st[key] += 1
        if case != "direct":
            st[key + " " + case] += 1
        exempt = stage != "native" and which in ("pure", "cap", "leaf")
        if stage == "post" and which == "open" and fee == s:
            exempt = True
        if exempt:
            if z.body() > x.body():
                st[key + " raised"] += 1
            continue
        if z.body() >= x.body():
            raise ArithmeticError(
                (
                    "nondecreasing return",
                    stage,
                    which,
                    case,
                    x.x,
                    z.x,
                    j,
                    s,
                    show_bt(x.tree),
                    show_bt(z.tree),
                )
            )
        st[stage + " strict"] += 1


def audit(d=1, n=100, seed=410, mode=0, limit=85):
    st = Counter()
    for t in pl.cases(d, n, seed, mode):
        if not all(t[1:]) or len(tuple(_word(t))) > limit:
            continue
        try:
            inspect(t, "native", st)
            a = ph.wave(t, None, False)
            inspect(a, "top", st)
            v = ph.post(a)
            inspect(v, "post", st)
        except Exception:
            print("failed", show_bt(t), flush=True)
            raise
        st["terms"] += 1
    return st


def from_words(firstdigit, n, seed):
    st = Counter()
    for item in graded_gate.samples(firstdigit, n, seed):
        try:
            h = graded_support.canonical(False, item)
            tree = main.yread(h)
            m = len(ts.leaves(False, h))
            z = main._decode(
                main.bwrite(tuple(main.get(False).tree(a, m) for a in tree))
            )
            v = ((),) + ph.low(z[1:], True)
            inspect(v, "post", st)
            a = ph.post(v, True)
            inspect(a, "top", st)
            t = ph.wave(a, None, True)
            inspect(t, "native", st)
            assert ph.inflate(t) == z
        except Exception:
            print("failed", item, flush=True)
            raise
        st["terms"] += 1
    return st


if __name__ == "__main__":
    import sys

    fn = from_words if sys.argv[1] == "y" else audit
    print(fn(*map(int, sys.argv[2:])))
