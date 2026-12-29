"""任意点可在最后一笔向较早的点付一枚回填，包含套叠。"""

from __future__ import annotations

from full import common as cm
from full import normal_y as ny
from full import ordinal_y as oy
from full import static_y as sy
from full import theta_y as ty
from full import weak_y as wy
from full.embedding import bt_standard
from low import static_norm as st
from low.native_bt import bt_step, show_bt

from . import chain_charged as cc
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
            if h != OMEGA or roles[c.index(OMEGA)] is not PLAIN:
                raise ArithmeticError("回填列所属点不合法")
            if any(v >= OMEGA for v in c[p + 1 :]):
                raise ArithmeticError("普通行无法抵达高父")
        elif st.top(c) >= OMEGA:
            raise ArithmeticError("普通列高度越界")
        if c[0] != st.ONE * (2 if roles[j] in (TOKEN, PLAIN) else 1):
            raise ArithmeticError("公共根强度错误")
        for v in c:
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
            root = c.index(OMEGA)
            d = len(graph[root][0])
            ps = []
            for j in range(i - 1, p, -1):
                if index[c[j]] > d:
                    raise ArithmeticError(("超过当前行上界", i, p, j))
                ps.extend([j] * (index[c[j]] - len(ps)))
            side = not ps and p == root
            ps.extend([p] * (d + 1 - len(ps)))
            graph.append((tuple(ps), side))
            if side:
                end = st.end(a, i, st.ONE)
                if end > i:
                    a = st.split(a, i, st.ONE, end)
                    tags.insert(i + 1, TOKEN)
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
            j = i + 1
            while j < len(a) and a[j][i] == OMEGA:
                r = j
                j += 1
                while j < len(a) and a[j][r]:
                    j += 1
            last = j - 1
            bound = 1 if side else h + 1
            if bound < len(levels):
                s = levels[bound]
                end = st.end(a, i, s)
                cross = any(
                    (
                        st.top(c) < a[j][i] < OMEGA
                        or a[j][i] == OMEGA
                        and max((u for u in a[j][i + 1 :] if u < OMEGA), default=())
                        > st.top(c)
                    )
                    for j in range(i + 1, last + 1)
                )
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
                p = a[i].index(OMEGA)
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


def surface(b):
    p = base.start(b)
    a = b[:p]
    if not cm.is_fixed_bt(a) or b[: p + 2] != cm.next_bt(a):
        raise ArithmeticError("未发现真实入口")
    i = p
    pos = {0: 0}
    cols = [()]
    roles = [cc.ROOT]
    while i < len(b):
        c = b[i]
        if not c:
            raise ArithmeticError("额外的根")
        q = c[0][0]
        if q not in pos:
            raise ArithmeticError(("不可见首父", i, q))
        pos = {t: j for t, j in pos.items() if t <= q}
        if len(c) == 1 and not c[0][1]:
            pair = base._tail(b, i, q)
            if not q or pair is None:
                raise ArithmeticError("弱挂接失败")
            v, end = pair
            if not v or v >= b or not bt_standard(v):
                raise ArithmeticError("非真降的弱挂接")
            cols.append(((pos[q], ()),))
            roles.append(v)
            del pos[q]
            i = end
            continue
        if any(j not in pos for j, h in c):
            raise ArithmeticError(("父不可见", i))
        pos[i] = len(cols)
        turned = c[-1][1] == (((i, ()), (0, ())),)
        new = []
        for z, h in c[:-1] if turned else c:
            v = cc.unhost(h, i)
            if h and (v >= b or base._plant(i, i + 1, v) != h or not bt_standard(v)):
                raise ArithmeticError(("非闭普通槽", i, z))
            new.append((pos[z], v))
        if turned:
            u = pos[c[-1][0]]
            if roles[u] not in (PLAIN, TOKEN):
                raise ArithmeticError(("特殊高向不可见点收费", i))
            new.append((u, base.op.OMEGA_EXP))
        cols.append(tuple(new))
        roles.append(TOKEN if turned else PLAIN)
        i += 1
    return a, tuple(cols), tuple(roles)


def raw(b, rec):
    a, g, t = surface(b)
    return materialize(rec(a), g, t, rec)


class Broad(f.Shape):
    def cap(self, b):
        q = cm.next_bt(b)
        return q[:-1] + (q[-1] + ((len(b), ()),),)

    def marker(self):
        return ty.GROUP + (13, 21)

    def read(self, b, rec):
        return ny.normalize(raw(b, rec))


conf = Broad()


def cap(b):
    return conf.cap(b)


def fixed_cap(b):
    return f.fixed_cap(b, conf)


def convert(b, resolve=None):
    return f.convert(b, resolve, count=conf)


def reverse(y, resolve=None):
    return f.reverse(y, resolve, count=conf)


def test():
    a = cm.U
    y = cm.Y_U
    for j in range(3):
        b = cap(a)
        w = f.next_raw(y, conf)
        z = ny.normalize(w)
        assert bt_standard(b) and wy.standard(z)
        assert f.is_edge(b, conf) and f.floor_bt(b, conf) == b
        assert convert(b) == z and reverse(z) == b
        if not j:
            print(show_bt(b), z)
            for n in range(1, 7):
                t = bt_step(b, n)
                v = convert(t)
                q = ny.normalize(wy.step(w, n, check=False))
                assert v < q < convert(bt_step(b, n + 1))
                assert reverse(v) == t
        a, y = b, z
    c = fixed_cap(cm.U)
    assert bt_standard(c) and f.index_bt(c, conf) == c
    for n in range(4):
        t = bt_step(c, n)
        v = ny.normalize(wy.step(f.next_raw(cm.Y_U, conf) + (6,), n, check=False))
        assert convert(t) == v and reverse(v) == t


if __name__ == "__main__":
    test()
