"""允许内部的单高标付到 0，见 colored_arms.md。"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations

from full import weak_y as wy
from full.embedding import bt_standard
from low import static_norm as st
from low.native_bt import bt_step, show_bt
from . import ordered_arms as oa
from .single_source import LOW, Strip
from .single_forest import _from_edges
from .strong_anchors import Q

LEAF = ((0, ()),)
MARK = ((1, ()),)
EPS0 = ((), ((0, ()), (0, ())))
EPS1 = EPS0 + (((0, ()), (0, ())),)


@dataclass(frozen=True)
class Arm(oa.Arm):
    def low_nodes(self):
        a = []

        def visit(t, p, cap):
            for i, (flag, children) in enumerate(t):
                if flag not in (0, 1) or flag > cap or i and t[i - 1] < t[i]:
                    raise ValueError("标志不能向下增大，各组兄弟必须弱降")
                a.append((p, flag))
                visit(children, len(a), flag)

        visit(self.forest, 0, 1)
        if not a:
            raise ValueError("段内森林非空")
        return tuple(a)


def _from_nodes(nodes):
    children = [[] for _ in range(len(nodes) + 1)]
    for j, (p, flag) in enumerate(nodes, 1):
        if not 0 <= p < j:
            raise ValueError("森林首父超界")
        children[p].append((flag, j))

    def visit(i):
        return tuple((flag, visit(j)) for flag, j in children[i])

    tree = visit(0)
    if Arm(2, tree).low_nodes() != tuple(nodes):
        raise ValueError("不符合先序")
    return tree


def encode(t, out=()):
    """按局部根和可选的双裸孩子编码；可接在已有表后。"""
    g = list(out)

    def emit(u, parent):
        for flag, children in u:
            p = len(g)
            g.append(() if parent is None else ((parent, ()),))
            if flag:
                g.append(((p, ()), (p, ())))
            emit(children, p)

    emit(t, None)
    return tuple(g)


@lru_cache(maxsize=1024)
def least(a):
    """ε₀ + ε₁·(s−2) + ∂U。末尾标准化只处理合法的无附高表。"""
    h = EPS0
    if a.depth > 2:
        h = ()
        for _ in range(a.depth - 2):
            p = len(h)
            h += ((),) + (((p, ()), (p, ())),) * 2
    u = a.forest
    u = u[1:] if all(node == (0, ()) for node in u) else u
    if u and u[0][0] and u[0][1] and h == EPS0:
        h = ()
    return st.normalize(encode(u, h))


def word(arms, tail=()):
    return oa.word(arms, tail)


def image(arms, tail=()):
    return oa.image(arms, tail, least)


def template(arms, n, tail=()):
    return oa.template(arms, n, tail, least)


def _read(parents, types):
    arms = []
    i, n = 3, len(parents)
    while i < n:
        start = i
        while i < n and types[i] < 0:
            i += 1
        if i == n:
            i = start
            break
        s = i - start
        root = i - 1
        entries = []
        while i < n and types[i] >= 0:
            entries.append((parents[i] - root, types[i]))
            i += 1
        if i == n:
            raise ValueError("末段未闭合")
        arms.append(Arm(s, _from_nodes(entries), parents[i] - start + 1))
        i += 1
    tail = ()
    if i < n:
        tail = _from_edges(tuple(0 if p == 2 else p - i + 1 for p in parents[i:]))
    return tuple(arms), tail


def _parse_word(w):
    y = Strip(w)
    if not wy.standard(w) or any(not p for p in y.parents[1:]):
        raise ValueError("输入必须是本族标准词")
    p = tuple(c[0] if c else -1 for c in y.parents)
    tags = tuple(int(q == 0) if len(c) == 1 else -1 for q, c in zip(y.upper, y.parents))
    args = _read(p, tags)
    if word(*args) != tuple(w):
        raise ValueError("不是本族的 Y 词")
    return args


def to_BT(w):
    return image(*_parse_word(w))


def from_BT(b):
    if tuple(b[:3]) != Q or any(not c for c in b[3:]):
        raise ValueError("不是本族 BT 表")
    p = tuple(c[0][0] if c else -1 for c in b)
    tags = tuple(0 if len(c) == 1 else 1 if len(c) == 2 and c[1] == (0, ()) else -1 for c in b)
    args = _read(p, tags)
    if image(*args) != tuple(b):
        raise ValueError("收费不符合本族公式")
    return word(*args)


def check(arms, nmax=2, tail=()):
    w, b = word(arms, tail), image(arms, tail)
    assert from_BT(b) == w and to_BT(w) == b
    assert all(bt_standard(least(a)) for a in arms)
    assert oa.check(arms, nmax, tail, least)


@lru_cache(maxsize=None)
def forests(n, cap=1):
    if not n:
        return ((),)
    return tuple(
        ((flag, sub),) + tail
        for flag in range(cap + 1)
        for i in range(n)
        for sub in forests(i, flag)
        for tail in forests(n - i - 1, flag)
        if not tail or (flag, sub) >= tail[0]
    )


def main(width=3, branches=2):
    count = 0
    all_trees = sorted(t for m in range(1, width + 1) for t in forests(m))
    samples = []
    for i, u in enumerate(all_trees):
        t = (Arm(3, u),)
        samples.append((word(t), image(t)))
        assert bt_standard(encode(u))
        s = 2 + i % 3
        check((Arm(s + 1, LEAF), Arm(s, u, s - 1)), branches, (oa.chain(s - 1) * 2,))
        count += 1
    assert all(a[0] < b[0] and a[1] < b[1] for a, b in zip(samples, samples[1:]))
    for i, (v, u) in enumerate(combinations(all_trees, 2)):
        s = 2 + i % 3
        check((Arm(s, u), Arm(s, v, s - 1)), branches)
        count += 1
    for m in range(5):
        t = EPS0
        for _ in range(m):
            t = EPS0 + tuple(
                tuple((p + 2, ()) for p, h in c) if c else ((0, ()),) for c in t
            )
        assert bt_step(EPS1, m) == t
    print("已核对", count, "个词及", count * branches, "个正支。")


if __name__ == "__main__":
    import sys
    if sys.argv[1:2] == ["--example"]:
        a = (Arm(3, MARK), Arm(3, LEAF))
        check(a)
        print(word(a), show_bt(image(a)))
    else:
        main(*(int(s) for s in sys.argv[1:]))
