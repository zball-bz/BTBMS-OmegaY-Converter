"""每列允许多枚根回填价。候选局部行分点与高层次的比较。"""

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

from . import chain_charged as cc
from . import fan_open as base
from . import fan_repeat as f
from .chain_open import PLAIN


def price(h, i, b):
    if not h:
        return ()
    rooted = cc.move(h, -i - 1)
    head = ((-1, ()), (-i - 1, ()))
    out = []
    j = 0
    while j < len(rooted) and rooted[j] == head:
        pair = base._tail(rooted, j + 1, j)
        if pair is None:
            raise ArithmeticError(("回填单元内的弱块未封闭", i, j, h))
        v, end = pair
        if v >= b or not bt_standard(v):
            raise ArithmeticError(("回填单元的下标未下降", i, j, v))
        if h[j + 1 : end] != base._plant(i + j + 1, i + j + 2, v):
            raise ArithmeticError("回填弱块还原错误")
        if out and out[-1] < v:
            raise ArithmeticError(("回填单元的幂指数递增", i, j, h, v))
        out.append(v)
        j = end
    pair = base._tail(rooted, j, -1)
    if pair is None or pair[1] != len(rooted):
        raise ArithmeticError(("最末普通块未闭合", i, j, h))
    z = pair[0]
    if z >= b or not bt_standard(z):
        raise ArithmeticError(("末普通指数没有真下降", i, j, z))
    if h[j:] != base._plant(i, i + j + 1, z):
        raise ArithmeticError("末普通块还原错误")
    return tuple(out), z


def surface(b, decode=price, *, inner=False):
    p = 1 if inner else base.start(b)
    a = b[:p]
    if not inner and (
        not cm.is_fixed_bt(a)
        or b[: p + 1] != cm.next_bt(a)[: p + 1]
        or b[p + 1][0][0] != p
        or b[p + 1][0][1][:1] != cm.next_bt(a)[p + 1][0][1]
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
            if not v or (not inner and v >= b) or not bt_standard(v):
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
            v = decode(h, i, b)
            new.append((pos[z], v))
        cols.append(tuple(new))
        roles.append(PLAIN)
        i += 1
    return a, tuple(cols), tuple(roles)


def local_cut(a, i):
    d = st.top(a[i])
    j = i + 1
    while j < len(a) and a[j][i] > d:
        b = j
        e = a[b][i]
        cuts = {e}
        while j < len(a) and (j == b or a[j][b]):
            w = a[j][i]
            if w > d:
                cuts.add(w)
                cuts.update(v for v in a[j][i + 1 :] if d < v < w)
            j += 1
        s = min(v[:k] for v in cuts for k in range(1, len(v) + 1) if v[:k] > d)
        if s < e:
            return s
    return None


def divide(a, tags, i, side):
    if side:
        end = st.end(a, i, st.ONE)
        if end > i:
            tags.insert(i + 1, PLAIN)
            a = st.split(a, i, st.ONE, end)
        return a
    while (s := local_cut(a, i)) is not None:
        end = st.end(a, i, s)
        if end <= i:
            raise ArithmeticError("无高孩子")
        tags.insert(i + 1, PLAIN)
        a = st.split(a, i, s, end)
    return a


def public(g, roles, *, inner=False):
    if not st.ordered(g):
        raise ValueError("无序表")
    a = st.rows(g)
    for i, c in enumerate(a[1:], 1):
        if c[0] != st.ONE * (2 if roles[i] is PLAIN else 1):
            raise ArithmeticError("公共根强度错误")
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
            a = divide(a, tags, i, side or (inner and i == 1))
        i += 1
    if not st.check(a):
        raise ArithmeticError("分列结果无序")
    return a, tuple(graph), tuple(tags)


def materialize(y, cols, roles, read, payload=None, *, root_value=None):
    a, graph, tags = public(cols, roles, inner=root_value is not None)
    roots = [(-1,)]
    for ps, _, _ in graph[1:]:
        roots.append(
            tuple(p if len(roots[p]) == j else roots[p][j] for j, p in enumerate(ps))
        )
    vals = {0: (2, 1)}
    raw = [] if root_value is not None else list(ty.strong(y))

    def attach(p, v, h):
        w = 2 * v - vals[p][0]
        if payload is not None:
            raw.extend(payload(w, h, read))
            return
        marks, z = h
        for t in marks:
            raw.extend((w, w + 2))
            if t:
                raw.extend(w + x for x in oy.thin(read(t)))
        if z:
            raw.extend(
                w - 1 + x for x in (oy.thin(read(z)) if marks else sy.payload(read(z)))
            )

    for i in range(1, len(graph)):
        ps, side, profile = graph[i]
        if i == 1 and root_value is not None:
            if ps != (0, 0):
                raise ArithmeticError("双裸根被移动")
            vals[i] = (root_value,)
            raw.extend((root_value, root_value + 2))
            continue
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


@dataclass(frozen=True)
class Coeff(f.Shape):
    d: int = 16

    def __post_init__(self):
        if type(self.d) is not int or self.d not in (14, 15, 16):
            raise ValueError("需要 14、15 或 16")

    def cap(self, b):
        p = len(b)
        x = p + 1
        c = (
            ((x, ()),)
            if self.d == 14
            else ((x + 1, ()),)
            if self.d == 15
            else ((x + 1, ()), (0, ()))
        )
        return b + (((0, ()), (0, ())), ((p, (((x, ()), (0, ())), c)),))

    def marker(self):
        return ty.GROUP + (self.d,)

    def read(self, b, rec):
        return ny.normalize(raw(b, rec))


conf = Coeff()


def cap(b, d=16):
    return Coeff(d).cap(b)


def fixed_cap(b, d=16):
    return f.fixed_cap(b, Coeff(d))


def convert(b, resolve=None, d=16):
    return f.convert(b, resolve, count=Coeff(d))


def reverse(y, resolve=None, d=16):
    return f.reverse(y, resolve, count=Coeff(d))


def test():
    for d in (14, 15, 16):
        tier = Coeff(d)
        a = cm.U
        for i in range(3):
            b = cap(a, d)
            w = f.next_raw(convert(a, d=d), tier)
            z = ny.normalize(w)
            assert bt_standard(b) and f.is_edge(b, tier)
            assert convert(b, d=d) == z and reverse(z, d=d) == b
            if not i:
                print(show_bt(b), z)
            for n in range(4 if not i else 2):
                t = bt_step(b, n)
                r = convert(t, d=d)
                assert r == ny.normalize(wy.step(w, n, check=False))
                assert reverse(r, d=d) == t
            a = b
        c = fixed_cap(cm.U, d)
        assert bt_standard(c) and f.index_bt(c, tier) == c
        for k in range(3):
            t = bt_step(c, k)
            w = f.next_raw(cm.Y_U, tier) + (6,)
            y = ny.normalize(wy.step(w, k, check=False))
            assert convert(t, d=d) == y and reverse(y, d=d) == t


if __name__ == "__main__":
    test()
