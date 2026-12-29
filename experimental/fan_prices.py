"""每列允许多枚根回填价。候选局部行分点与高层次的比较。"""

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
from .chain_open import OMEGA, OMEGA_EXP, PLAIN, split


def surface(b):
    p = base.start(b)
    a = b[:p]
    if (
        not cm.is_fixed_bt(a)
        or b[: p + 1] != cm.next_bt(a)[: p + 1]
        or b[p + 1][0] != cm.next_bt(a)[p + 1][0]
    ):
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
        new = []
        for z, h in c:
            if h == (((i, ()), (0, ())),):
                v = OMEGA_EXP
            else:
                v = cc.unhost(h, i)
                if h and (
                    v >= b or base._plant(i, i + 1, v) != h or not bt_standard(v)
                ):
                    raise ArithmeticError(("非闭普通槽", i, z))
            new.append((pos[z], v))
        cols.append(tuple(new))
        roles.append(PLAIN)
        i += 1
    return a, tuple(cols), tuple(roles)


def divide(a, tags, i, side, levels):
    if side:
        end = st.end(a, i, st.ONE)
        if end > i:
            tags.insert(i + 1, PLAIN)
            a = st.split(a, i, st.ONE, end)
        return a
    d = st.top(a[i])
    if d == levels[-1]:
        return a
    top = OMEGA * (d.count(OMEGA_EXP) + 1)
    after = levels[levels.index(d) + 1]
    j = i + 1
    while j < len(a) and a[j][i] >= top:
        child = j
        j += 1
        while j < len(a) and a[j][child]:
            j += 1
    last = j - 1
    cross = any(
        d < a[j][i] < top or a[j][i] >= top and any(d < v < top for v in a[j][i + 1 :])
        for j in range(i + 1, last + 1)
    )
    if cross:
        s = after
        assert s < top
    elif any(a[j][i] > top for j in range(i + 1, last + 1)):
        s = top
    else:
        end = st.end(a, i, after)
        if end > last:
            a = split(a, tags, i, after, last, end)
        return a
    end = st.end(a, i, s)
    if end <= i:
        raise ArithmeticError(("无高孩子", d, top, s))
    tags.insert(i + 1, PLAIN)
    t = st.split(a, i, s, end)
    return divide(t, tags, i, side, levels) if s == top and after < top else t


def public(g, roles):
    if not st.ordered(g):
        raise ValueError("无序表")
    a = st.rows(g)
    levels = {(), st.ONE, st.ONE * 2}
    for i, c in enumerate(a[1:], 1):
        if c[0] != st.ONE * (2 if roles[i] is PLAIN else 1):
            raise ArithmeticError("公共根强度错误")
        for v in c:
            levels.update(v[:j] for j in range(1, len(v) + 1))
    levels = sorted(levels)
    graph = []
    tags = list(roles)
    i = 0
    while i < len(a):
        c = a[i]
        ps = []
        profile = []
        for j in reversed(range(i)):
            v = c[j]
            if v <= (profile[-1] if profile else ()):
                continue
            path = graph[j][2] if j else (st.ONE, st.ONE * 2)
            d = path[-1] if path else ()
            if v > d:
                if st.rise(d, v[-1]) != v:
                    raise ArithmeticError(("非主扩行", i, j, v, d))
                use = path + (v,)
            elif v in path:
                use = path[: path.index(v) + 1]
            else:
                raise ArithmeticError(("缺口", i, j, v, path, g))
            if tuple(profile) != use[: len(profile)]:
                raise ArithmeticError(("前缀错位", i, j, tuple(profile), use, g))
            ps.extend([j] * (len(use) - len(profile)))
            profile = list(use)
        side = bool(
            ps
            and profile[-1][-1]
            and ps[0] == ps[-1]
            and len(graph[ps[0]][0]) == len(ps) - 1
        )
        graph.append((tuple(ps), side, tuple(profile)))
        if tags[i] is PLAIN:
            a = divide(a, tags, i, side, levels)
        i += 1
    if not st.check(a):
        raise ArithmeticError("分列结果无序")
    return a, tuple(graph), tuple(tags)


def materialize(y, cols, roles, read):
    a, graph, tags = public(cols, roles)
    roots = [(-1,)]
    for ps, _, _ in graph[1:]:
        roots.append(
            tuple(p if len(roots[p]) == j else roots[p][j] for j, p in enumerate(ps))
        )
    vals = {0: (2, 1)}
    raw = list(ty.strong(y))

    def attach(p, v, h):
        w = 2 * v - vals[p][0]
        if h == OMEGA_EXP:
            raw.extend((w, w + 2))
        else:
            raw.extend(w - 1 + x for x in sy.payload(read(h)))

    for i in range(1, len(graph)):
        ps, side, profile = graph[i]
        if tags[i] is PLAIN:
            r = [1 + int(side)]
            for j in reversed(range(len(ps))):
                r.append(r[-1] + vals[ps[j]][j])
            vals[i] = tuple(reversed(r))
            v = r[-1]
            raw.append(v)
            h = profile[-1][-1]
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


def raw(b, rec):
    a, g, t = surface(b)
    return materialize(rec(a), g, t, rec)


class Prices(f.Shape):
    def cap(self, b):
        p = len(b)
        x = p + 1
        return b + (((0, ()), (0, ())), ((p, (((x, ()), (0, ())), ((x, ()),))),))

    def marker(self):
        return ty.GROUP + (14,)

    def read(self, b, rec):
        return ny.normalize(raw(b, rec))


conf = Prices()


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
    for i in range(4):
        b = cap(a)
        w = f.next_raw(convert(a), conf)
        z = ny.normalize(w)
        assert bt_standard(b) and f.is_edge(b, conf)
        assert convert(b) == z and reverse(z) == b
        if i == 0:
            print(show_bt(b), z)
        for k in range(5 if not i else 2):
            t = bt_step(b, k)
            assert convert(t) == ny.normalize(wy.step(w, k, check=False))
            assert reverse(convert(t)) == t
        a = b
    b = fixed_cap(cm.U)
    assert bt_standard(b) and f.index_bt(b, conf) == b
    for k in range(4):
        t = bt_step(b, k)
        w = f.next_raw(cm.Y_U, conf) + (6,)
        y = ny.normalize(wy.step(w, k, check=False))
        assert convert(t) == y and reverse(y) == t


if __name__ == "__main__":
    test()
