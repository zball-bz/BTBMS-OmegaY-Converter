"""一级回填列以及在同一所属点上借用另一回填列的第一行。见 fan_relay.md。"""

from __future__ import annotations

from dataclasses import dataclass

from full import common as cm
from full import normal_y as ny
from full import ordinal_y as oy
from full import static_y as sy
from full import theta_y as ty
from full import weak_y as wy
from full.embedding import bt_standard
from low import static_norm as st
from low.native_bt import bt_step, show_bt

from . import fan_open as base
from . import fan_repeat as f
from .chain_open import OMEGA, PLAIN, TOKEN, split


def public(g, roles):
    if not st.ordered(g):
        raise ValueError("带回填列的表无序")
    a = st.rows(g)
    levels = {(), st.ONE, st.ONE * 2}
    for j, c in enumerate(a[1:], 1):
        if roles[j] == TOKEN:
            p, h = st.winner(c)
            if h != OMEGA or roles[p] is not PLAIN:
                raise ArithmeticError("回填列所属点不合法")
            w = g[j][0][0]
            if w != p and (roles[w] != TOKEN or a[w][p] != OMEGA or c[w] != st.ONE):
                raise ArithmeticError("第一行越出所属点的回填子树")
        elif st.top(c) >= OMEGA:
            raise ArithmeticError("普通列高度越界")
        if c[0] != st.ONE * (2 if roles[j] in (TOKEN, PLAIN) else 1):
            raise ArithmeticError("公共根强度错误")
        for z, v in enumerate(c):
            if roles[z] == TOKEN and v > st.ONE:
                raise ArithmeticError("越过回填列第一行")
            if v != OMEGA:
                levels.update(v[:j] for j in range(1, len(v) + 1))
    levels = sorted(levels)
    index = {w: j for j, w in enumerate(levels)}
    tags = list(roles)
    graph = []
    i = 0
    while i < len(a):
        c = a[i]
        if tags[i] == TOKEN:
            p = st.last(c, OMEGA)
            w = max(j for j, u in enumerate(c) if u)
            graph.append(((w,) + (p,) * len(graph[p][0]), w == p))
            i += 1
            continue
        h = index[st.top(c)]
        ps = []
        for j in reversed(range(i)):
            ps.extend([j] * (index[c[j]] - len(ps)))
            if len(ps) == h:
                break
        side = bool(
            h and levels[h][-1] and ps[0] == ps[-1] and len(graph[ps[0]][0]) == h - 1
        )
        graph.append((tuple(ps), side))
        if tags[i] is PLAIN:
            last = base.op.enclosure(a, i, True)
            bound = 1 if side else h + 1
            if bound < len(levels):
                s = levels[bound]
                end = st.end(a, i, s)
                cross = any(st.top(c) < a[j][i] < OMEGA for j in range(i + 1, last + 1))
                if cross or end > last or side and end > i:
                    a = split(a, tags, i, s, i if side or cross else last, end)
        i += 1
    if not st.check(a):
        raise ArithmeticError("分列结果无序")
    return a, tuple(graph), tuple(tags), levels


def materialize(y, cols, roles, read):
    a, graph, tags, levels = public(cols, roles)
    roots = [(-1,)]
    for ps, _ in graph[1:]:
        roots.append(
            tuple(p if len(roots[p]) == r else roots[p][r] for r, p in enumerate(ps))
        )
    vals = {0: (2, 1)}
    raw = list(ty.strong(y))

    def attach(p, v, h):
        raw.extend(2 * v - vals[p][0] - 1 + x for x in sy.payload(read(h)))

    def supply(p):
        v = 2 + sum(vals[p])
        w = 2 * v - vals[p][0]
        raw.extend((v, w, w + 2))

    for i in range(1, len(graph)):
        ps, side = graph[i]
        if tags[i] in (PLAIN, TOKEN):
            r = [1 + int(side)]
            for j in reversed(range(len(ps))):
                r.append(r[-1] + vals[ps[j]][j])
            vals[i] = tuple(reversed(r))
            v = r[-1]
            raw.append(v)
            if tags[i] == TOKEN:
                p = ps[-1]
                if side:
                    w = 2 * v - vals[p][0]
                    raw.extend((w, w + 2))
                else:
                    h = st.child(a, i, p)
                    if i + 1 == len(graph) or not a[i + 1][h]:
                        supply(p)
                continue
            h = levels[len(ps)][-1]
            if side:
                attach(ps[0], v, h)
            elif h:
                p = roots[i][-1]
                start = st.child(a, i, p)
                if i + 1 == len(graph) or not a[i + 1][start]:
                    v = 2 + sum(vals[p])
                    raw.append(v)
                    attach(p, v, h)
        else:
            if side or len(ps) != 1:
                raise ArithmeticError("独立弱块被改动")
            raw.extend(vals[ps[0]][0] + x for x in oy.thin(read(tags[i])))
    return tuple(raw)


@dataclass(frozen=True)
class Relay(f.Shape):
    def cap(self, b):
        x = len(b) + 1
        return cm.next_bt(b) + (((x, ()), (x, ())),)

    def marker(self):
        return ty.GROUP + (13, 18)

    def read(self, b, rec):
        a, g, t = base.surface(b, relay=True)
        return ny.normalize(materialize(rec(a), g, t, rec))


def cap(b):
    return Relay().cap(b)


def fixed_cap(b):
    return f.fixed_cap(b, Relay())


def convert(b, resolve=None):
    return f.convert(b, resolve, count=Relay())


def reverse(y, resolve=None):
    return f.reverse(y, resolve, count=Relay())


def test():
    a = cm.U
    y = cm.Y_U
    tier = Relay()
    for j in range(3):
        b = cap(a)
        w = f.next_raw(y, tier)
        z = ny.normalize(w)
        print(show_bt(b), z)
        assert bt_standard(b) and wy.standard(z)
        assert f.is_edge(b, tier) and f.floor_bt(b, tier) == b
        assert convert(b) == z and reverse(z) == b
        if not j:
            for n in range(5):
                c = bt_step(b, n)
                v = convert(c)
                assert reverse(v) == c
                t = ny.normalize(wy.step(w, n, check=False))
                assert v < t < convert(bt_step(b, n + 1))
        a, y = b, z
    c = fixed_cap(cm.U)
    assert bt_standard(c) and f.index_bt(c, tier) == c
    for n in range(3):
        t = bt_step(c, n)
        v = ny.normalize(wy.step(f.next_raw(cm.Y_U, tier) + (6,), n, check=False))
        assert convert(t) == v and reverse(v) == t


if __name__ == "__main__":
    test()
