"""由 BT 物理表直接判断不能同步拉开的分界。分析函数无需调用 Y。"""

from __future__ import annotations

import sys
from collections import Counter
from dataclasses import dataclass

from full import double_code as dc
from full import grades as gr
from full import template_self as sf
from low.native_bt import show_bt

from . import graded_letters as g
from . import graded_letters_caps as cap
from . import graded_static as ph
from . import graded_support as su
from . import pulse_caps as pc


@dataclass(frozen=True, slots=True)
class Event:
    column: tuple
    slot: int
    grade: int
    opening: int
    path: tuple


def events(t):
    """只扫已办最高档和保护档的实际公用列。路径从后槽的实父开始。"""

    def walk(F, stack, active, here):
        base = len(stack)
        for i, c in enumerate(F):
            z = base + i
            public = z == 0 or pc.active(c, active)
            if c and public:
                weights = tuple(pc.weights(c, z))
                for j, (_, h) in enumerate(c[:-1]):
                    W = weights[j]
                    d, v = cap.split(pc.price(h, z))
                    if not d or v or len(W) < 2:
                        continue
                    e, body = cap.split(W[-2])
                    if e < d or not body or len(body[0]) < 2:
                        continue
                    s = body[0][1][0][1]
                    if W[-2] != cap.ref(s, e) or not all(
                        cap.earlier(a, s) for a in W[:-2]
                    ):
                        continue
                    q, next_h = c[j + 1]
                    if pc.price(next_h, z) > cap.L(d):
                        continue
                    path = [q]
                    while q > s:
                        q = next(
                            (
                                x
                                for (x, _), w in zip(stack[q], pc.weights(stack[q], q))
                                if w > W
                            ),
                            -1,
                        )
                        path.append(q)
                    if q == s:
                        yield Event(here + (i,), j, d, e + 1, tuple(path))
            stack += (c,)
            active += (True if public else None,)
            for j, (_, h) in enumerate(c):
                if h:
                    yield from walk(h, stack, active, here + (i, j))

    yield from walk(t, (), (), ())


def packed_heads(U, m):
    roots = g.bread(g._encode(U))
    return {g.old.pack(True, j, m)[0] for j in su.doubles(True, roots)}


class Analyzer:
    def __init__(self, verify=False, st=None):
        self.where = {}
        self.seen = set()
        self.verify = verify
        self.st = st if st is not None else Counter()

    def head(self, h):
        if h in self.seen:
            return
        self.seen.add(h)
        if not sf.stable(True, h):
            lift = sf.lift(True, h)
            for f in lift.high + sf.pieces(True, lift):
                self.head(f)
            return
        m = max((sf.index(True, t) + 1 for t in sf.leaves(True, h)), default=0)
        t = g._decode(h)
        U = ph.upper(t)
        seen = set()
        for e in events(U):
            self.st["events"] += 1
            self.st["longest"] = max(self.st["longest"], len(e.path) - 1)
            seen.add(e.grade + 1)
            self.where.setdefault(e.grade + 1, (h, e))
        self.st["self"] += 1
        heads = packed_heads(U, m)
        self.st["packs"] += len(heads)
        if self.verify:
            T = ((),) + ph.low(U[1:])
            assert seen == {e.grade + 1 for e in events(T)}, ("low", show_bt(t), seen)
            assert heads == packed_heads(T, m), (
                "packed",
                show_bt(t),
                m,
                heads,
                packed_heads(T, m),
            )
            self.st["changed"] += int(U != T)
        for f in heads:
            self.head(f)

    def node(self, n):
        for e in sf.leaves(True, n.head):
            self.epsilon(e)
        self.head(su.canonical(True, n.head))
        for v in n.children:
            self.node(v)
        self.cnf(n.exponent)

    def epsilon(self, e):
        if (None, e) in self.seen:
            return
        self.seen.add((None, e))
        for d in dc.encode(True, e, check=False):
            self.node(dc.tree(True, d))

    def cnf(self, v):
        for e in set(sf.ep.leaves(sf.ep.cnf(v, "bt"))):
            self.epsilon(e)


def blocked(b, *, check=True, verify=False, st=None):
    """原生 BT → 不能同步拉开的 k 列表及第一处物理证书。"""
    if check and (b >= g.B_TOP or not g.bt_standard(b)):
        raise ValueError("需要界内原生标准表。")
    a = Analyzer(verify, st)
    a.cnf(b)
    return dict(sorted(a.where.items()))


def blocked_code(code, *, verify=False):
    """以连续编号检查压缩码。证书中的头及级别使用连续编号，字典键已还原。"""
    from .grade_gap import b_levels, move_bt

    levels = sorted(b_levels(code))
    d = {x: i for i, x in enumerate(levels)}
    b = gr.decode(move_bt(code, d.__getitem__), check=True)
    return {
        levels[k - 1] + 1: cert
        for k, cert in blocked(b, check=False, verify=verify).items()
    }


def compare(y, st, stepped=True):
    from . import grade_gap as gap
    from . import grade_gap_marks as marks

    b = g.predict(y, check=False)
    code = gr.encode(b, check=False)
    M = set(marks.blocked(y))
    N = set(blocked(b, check=False, verify=True, st=st))
    assert M == N, (y, show_bt(b), M, N)
    assert N == set(blocked_code(code)), ("compressed", y, M)
    st["terms"] += 1
    if not stepped:
        return
    levels = gap.b_levels(code)
    f = lambda t: t + max(t - 1, 0)
    v = gr.decode(gap.move_bt(code, f))
    blocked_actual = set(blocked(v, check=False, verify=True))
    assert blocked_actual == {f(k - 1) + 1 for k in M}, (
        "natural",
        M,
        levels,
        show_bt(b),
        show_bt(v),
    )
    st["lifted"] += 1


def words(d=5, n=600, width=7, seed=443, step=1):
    from .high_slice_checks import cases

    st = Counter()
    for y in cases(d, width, n, seed, False):
        try:
            compare(y, st, step)
        except Exception:
            print("bad", y, flush=True)
            raise
    return st


def headers(d=3, n=60, seed=72, mode=0, limit=72, after=220):
    from low.native_bt import _word

    from . import grade_gap_marks as marks
    from . import graded_preledger as source

    st = Counter()
    for t in source.cases(d, n, seed, mode):
        if not all(t[1:]) or any(c in [g.bare(0), g.bare(0, 0)] for c in t[1:]):
            continue
        if len(tuple(_word(t))) > limit:
            continue
        h = su.canonical(True, g._encode(t))
        if not sf.stable(True, h):
            continue
        if len(tuple(_word(ph.upper(g._decode(h))))) > after:
            continue
        a = Analyzer(True, st)
        a.head(h)
        yh = g.translate(h, True, check=False)
        r = marks.Analyzer()
        r.head(yh)
        assert set(r.where) == set(a.where), (
            "counter",
            show_bt(t),
            yh,
            a.where,
            r.where,
        )
        st["headers"] += 1
    return st


if __name__ == "__main__":
    cmd, *args = sys.argv[1:]
    print({"words": words, "headers": headers}[cmd](*map(int, args)))
