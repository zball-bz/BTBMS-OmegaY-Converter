"""外名 q 的相对局部表。每个运行只固定一对同秩的共同不动点。
以单词展开实现真正 Y 与 BT 的反查，具体假设见 chain_chi.md。"""

from __future__ import annotations

from functools import lru_cache

from full import normal_y as ny
from full import ordinal_y as oy
from full import static_bt as sb
from full import static_y as sy
from full import theta_y as ty
from full import weak_y as wy
from full.embedding import bt_standard
from low import bridge, plain_y
from low import static_norm as st
from low.native_bt import bt_step, show_bt

from . import cnf_upper as cnf
from .chain_groups import Groups
from .chain_lift import Outside, Point, move
from .chain_static import present

D = (4,)
G = (3,)
INIT = bridge._INITIAL
INNER = bridge._INNER


def _tag(index):
    return (1, index, 0)


def _atom(index):
    return ((), ((0, _tag(index)),))


def _small(y):
    return (0, y) if y else ()


def _columns(cols, offset, outer):
    return tuple(tuple((offset + p, h) for p, h in c) or outer for c in cols)


def _end(b, i):
    j = i + 1
    while j < len(b) and b[j] and b[j][0][0] >= i:
        j += 1
    return j


def _strip(t, start, p):
    return tuple(() if c == ((p, ()),) else move((c,), -start)[0] for c in t)


def _open(h, x):
    return bool(h and len(h[0]) == 2 and h[0][0] == (x, ()) and not h[0][1][1])


def limits(p):
    a = p.b
    z = len(a)
    b = a + (((0, ()), (0, ())), ((z, (((z + 1, ()), (z, ())),)),), ((z, ()), (z, ())))
    y = ty.strong(p.y) + (4, 9, 14, 17, 7)
    return b, y


def _roots(atoms):
    """虚拟根的第一行记忆。弱块的插入在行读取后进行。"""
    roots = plain_y.row_roots(atoms)
    count = len(atoms)
    end = list(range(1, count + 1))
    for j in reversed(range(count)):
        p, _ = atoms[j]
        if p:
            end[p[0]] = max(end[p[0]], end[j])
    omitted = set()
    heads = {}
    names = {}
    out = []
    for j, (p, h) in enumerate(atoms):
        if h is not None:
            heads[p[0]] = j
        if j in omitted:
            continue
        names[j] = len(out)
        col = []
        for r, (u, q) in enumerate(zip(p, roots[j])):
            a = heads.get(q)
            e = ()
            if a is not None and j < end[a]:
                if r + 1 < len(p) or h is not None or j + 1 < end[a]:
                    e = atoms[a][1]
                elif (
                    j + 1 < count
                    and atoms[j + 1][1] is not None
                    and atoms[j + 1][0][0] == q
                ):
                    e = atoms[j + 1][1]
                    if end[j + 1] == j + 2:
                        omitted.add(j + 1)
            parent = names[u]
            while col and col[-1][0] == parent and col[-1][1] < e:
                col.pop()
            col.append((parent, e))
        out.append(tuple(col))
    return tuple(
        () if c == ((0, ()),) else tuple((p - 1, h) for p, h in c) for c in out[1:]
    ), names


class RelativeChi:
    def __init__(self, p, lower_y=None, lower_b=None):
        if not sy.fixed(p.y) or not p.b or p.b[0] or () in p.b[1:]:
            raise Outside("需要单根的共同不动点基表")
        self.p = p
        self.A = p.b
        self.Y = p.y
        self.R = ty.strong(self.Y)
        self.lower_b = lower_b if lower_b else Groups().from_BT
        self.lower_y = lower_y if lower_y else Groups().to_BT
        self.X, self.Z = limits(p)
        if not bt_standard(self.X):
            raise Outside("未通过 BT 实际上端校验")
        self.end = ny.normalize(self.Z)
        for name in (
            "as_low",
            "b_expr",
            "b_stat",
            "recover",
            "y_expr",
            "y_stat",
            "to",
            "reverse",
        ):
            setattr(self, name, lru_cache(maxsize=4096)(getattr(self, name)))

    def as_low(self, word):
        if word >= self.Y:
            raise Outside("普通原子越过接口")
        return tuple(tuple((p, _small(v)) for p, v in c) for c in present(word))

    def label(self, g):
        if not g:
            return ()
        if len(g) < 2 or not g[1] or not g[1][0][1] or g[1][0][1][0] == 0:
            if any(h and h[0] for c in g for _, h in c):
                raise Outside("低原子分支出现更高活值")
            val = sy.materialize(
                tuple(tuple((p, h[1] if h else ()) for p, h in c) for c in g)
            )
            if val >= self.Y:
                raise Outside("低项重算越过已知阈值")
            return _small(val)
        return bridge._label(g)

    def b_expr(self, t):
        if t < self.A:
            return _small(self.lower_b(t))
        return self.label(self.b_stat(t))

    def b_stat(self, t):
        if t < self.A:
            return self.as_low(self.lower_b(t))
        if t[: len(self.A)] != self.A:
            raise Outside(("BT 缺少共同前缀", show_bt(t)))
        return self.scan(t, False)

    def b_inner(self, h, x):
        def rename(p):
            if p == 0:
                return 0
            if p == x:
                return 2
            if p < x:
                raise Outside(("这一层出现第二个早名", p, x))
            return p - x + 3

        def moveall(h):
            return tuple(tuple((rename(p), moveall(t)) for p, t in c) for c in h)

        t = ((), (), INNER[2], ()) + moveall(h)
        return (2, self.scan(t, True, True))

    def scan(self, t, active, inner=False):
        """active 保留当前名字作局部表，inner 另含四个虚拟位置。"""
        if inner:
            names = {0: 0, 2: 2}
            out = list(INNER)
            i = 4
        else:
            names = {0: 0}
            out = list(INIT if active else _atom(INIT))
            i = len(self.A)
        while i < len(t):
            c = t[i]
            if not c:
                sub = self.b_stat(move(t[i:], -i))
                out.extend(_columns(sub, len(out), ()))
                break
            p, h = c[0]
            names[i] = len(out)
            if len(c) == 1 and not h:
                j = _end(t, i)
                v = _strip(t[i:j], i, p)
                out.extend(_columns(self.b_stat(v), len(out), ((names[p], ()),)))
                i = j
                continue
            if (
                not active
                and p == 0
                and c == ((0, ()), (0, ()))
                and i + 1 < len(t)
                and t[i + 1]
                and _open(t[i + 1][0][1], i + 1)
            ):
                j = _end(t, i)
                g = self.scan(t[:j], True)
                out.append(c)
                out.append(((names[i], _tag(g)),))
                i = j
                continue
            col = []
            for p, h in c:
                if _open(h, i):
                    q = h[0][1][0]
                    if q == p and not inner and len(t[p]) == 2 and t[p][-1][0] == 0:
                        if not active:
                            raise Outside("保留记号未在局部段中")
                        label = G
                    elif q == 0 and active:
                        label = self.b_inner(h, i)
                    else:
                        raise Outside(("开放高不能重基", show_bt(t), p, i, q))
                else:
                    v = _strip(h, i + 1, i)
                    label = self.b_expr(v)
                col.append((names[p], label))
            out.append(tuple(col))
            i += 1
        return st.normalize(tuple(out), verify=True)

    def group(self, g):
        """按段折成外部静态表。每一段的下标包括同一公共根下所有较早段。"""
        if g[:2] != INIT:
            raise Outside("局部段的虚拟首列不符")
        out = list(_atom(INIT))
        i = 2
        names = {0: 0}
        while i < len(g):
            c = g[i]
            names[i] = len(out)
            if (
                c == ((0, ()), (0, ()))
                and i + 1 < len(g)
                and g[i + 1]
                and g[i + 1][0][0] == i
                and g[i + 1][0][1] >= (2,)
            ):
                j = _end(g, i)
                u = st.normalize(g[:j], verify=True)
                out.append(c)
                out.append(((names[i], _tag(u)),))
                i = j
                continue
            if any(h >= (2,) for p, h in c):
                raise Outside(("越过局部段的高", g))
            out.append(tuple((names[p], h) for p, h in c))
            i += 1
        return st.normalize(tuple(out), verify=True)

    def recover(self, y):
        if y < self.Y:
            return self.as_low(y)
        if y == self.Y:
            return _atom(INIT)
        if y == self.end:
            return self.y_stat(self.Z)
        if y > self.end:
            raise Outside(("实参高于当前上端", y))
        return self.y_stat(
            bridge._locate(
                self.Z, y, lambda v, i: wy.step(v, i, check=False), ny.normalize
            )
        )

    def y_expr(self, u):
        y = ny.normalize(u)
        if y < self.Y:
            return _small(y)
        if y == self.Y:
            return _tag(INIT)
        if u[: len(self.R)] == self.R:
            return self.label(self.y_stat(u))
        return self.label(self.recover(y))

    def y_stat(self, y):
        """只在上端真实支及已核对的内部原始词上使用。超出前缀时先用原生秩反查。"""
        if y[: len(self.R)] != self.R:
            t = ny.normalize(y)
            return self.recover(t)
        if 1 in y[1:]:
            out = ()
            for c in oy.components(y):
                out += _columns(self.recover(ny.normalize(c)), len(out), ())
            return st.normalize(out, verify=True)
        if min(y[2:]) < 4:
            beta = oy.log_omega(y)
            if beta >= ny.normalize(y):
                raise Outside(("非严格对数", y, beta))
            g = self.recover(beta)
            return st.normalize(((),) + _columns(g, 1, ((0, ()),)), verify=True)

        rows = wy.rows(y, check=False)
        data = [((), False, 1), ((0,), False, 2)]
        names = {0: 0, 1: 1}
        for i in range(len(self.R), len(y)):
            names[i] = len(data)
            ps = tuple(names[p] for h, p in rows[i])
            high = bool(ps) and wy.degree(rows[i][-1][0]) > 0
            if high:
                ps = ps[:-1]
            data.append((ps, high, y[i]))
        return self.parse(data)

    def parse(self, data, inner=False, ending=()):
        """每个位置带原来的数字，重新编号时仍能解出弱根和普通副列的实参。"""
        if inner:
            initial = [
                ((), None),
                ((0,), None),
                ((1, 1), D),
                ((1, 1), None),
                ((3, 3, 3), G),
            ]
            names = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4}
            i = 5
        else:
            initial = [((), None), ((0,), None), ((1, 1), D)]
            names = {0: 0, 1: 1}
            i = 2
        n = len(data)
        active = list(initial)
        weak = {}

        def p_end(pos):
            y = pos + 1
            while y < n and data[y][0] and data[y][0][0] >= pos:
                y += 1
            return y

        while i < n:
            names[i] = len(active)
            ps, high, val = data[i]
            j = i + 1
            h = None
            if high:
                m = ps[0]
                if not all(k == m for k in ps):
                    raise Outside(("主列的父号不同", i, ps))

                def same(k, i=i, ps=ps):
                    return k < n and data[k][1] and data[k][0] == (i,) + ps[1:]

                def paired(k, same=same):
                    return (
                        same(k)
                        and k + 1 < n
                        and not data[k + 1][1]
                        and len(data[k + 1][0]) == 2
                        and data[k + 1][0][0] == k
                    )

                if paired(j) and data[j + 1][0][1] == m and len(data[m][0]) == 2:
                    h = G
                    j += 2
                else:
                    supported = None
                    if paired(j) and data[j + 1][0][1] == 1:
                        supported = [
                            ((), False, 1),
                            ((0,), False, 2),
                            ((1, 1), False, 4),
                            ((1, 1), False, 4),
                            ((3, 3, 3), False, 8),
                        ]
                        while paired(j) and data[j + 1][0][1] == 1:
                            first = j
                            k = p_end(j)
                            ids = {first: len(supported), 1: 1}
                            supported.append(((3, 1), False, data[first][2]))
                            j += 1
                            if p_end(j) == j + 1:
                                j += 1
                            while j < k:
                                ids[j] = len(supported)
                                pp, flag, v = data[j]
                                supported.append((tuple(ids[x] for x in pp), flag, v))
                                j += 1
                    beg = j
                    while same(j):
                        j = p_end(j)
                    v = tuple(
                        a - 2 * val + data[m][2] + 1 for ps0, high0, a in data[beg:j]
                    )
                    if supported:
                        tail = self.recover(ny.normalize(v)) if v else ()
                        h = (2, self.parse(supported, True, tail))
                    else:
                        if all(x == 1 for x in v):
                            v = v + (1,)
                        h = self.y_expr(v)
            if len(ps) == 1 and not high:
                k = p_end(i)
                v = (1,) + tuple(a - data[ps[0]][2] + 1 for _, _, a in data[i:k])
                if k > i + 1:
                    if v[: len(self.R)] == self.R and 2 not in v[2:] and 3 not in v[2:]:
                        g = self.y_stat(v)
                    else:
                        if v[1] != 2:
                            raise Outside(("缺少第一行薄根", i, v))
                        beta = oy.log_omega(v)
                        g = self.recover(beta)
                    weak[len(active)] = g
                    j = k
            active.append((tuple(names[p] for p in ps), h))
            i = j
        g, ids = _roots(tuple(active))
        weak = {ids[j] - 1: v for j, v in weak.items()}
        positions = {}
        out = []
        for i, c in enumerate(g):
            positions[i] = len(out)
            if i in weak:
                if c and (len(c) != 1 or c[0][1]):
                    raise Outside("弱块首位并非一裸")
                out.extend(
                    _columns(
                        weak[i], len(out), ((positions[c[0][0]], ()),) if c else ()
                    )
                )
            else:
                out.append(tuple((positions[p], h) for p, h in c))
        if inner:
            out.extend(_columns(ending, len(out), ((2, ()),)))
            return st.normalize(tuple(out), verify=True)
        return self.group(tuple(out))

    def to(self, b):
        if b == self.A:
            return self.Y
        if b == self.X:
            return self.end
        if b < self.A:
            return self.lower_b(b)
        if b > self.X:
            raise Outside("超出当前相对外名上端")
        k = self.b_stat(b)
        out = bridge._locate(
            self.Z, k, lambda y, j: wy.step(y, j, check=False), self.y_stat
        )
        return ny.normalize(out)

    def reverse(self, y):
        if y == self.end:
            return self.X
        if y == self.Y:
            return self.A
        if y < self.Y:
            return self.lower_y(y)
        if y > self.end:
            raise Outside("超出当前相对外名上端")
        return bridge._locate(self.X, self.recover(y), bt_step, self.b_stat)


class ChiConverter:
    """默认使用已知低段和本文件的相对区间。可另给解较低实参的一对函数。"""

    def __init__(self, lower_y=None, lower_b=None):
        self.lower_y = lower_y
        self.lower_b = lower_b
        self.zone = lru_cache(maxsize=256)(self.zone)
        self._to = lru_cache(maxsize=4096)(self._to)
        self._from = lru_cache(maxsize=4096)(self._from)
        self.short = Groups(lower_y, lower_b)

    def zone(self, levels):
        return RelativeChi(Point.at(levels), self._to, self._from)

    def _from(self, b):
        if b <= sb.BT_TOP:
            return sb.from_BT(b, check=False)
        levels = cnf.bt_height(b, check=False)
        if levels == (1,):
            if self.lower_b:
                return self.lower_b(b)
            raise Outside("尚未处理的低段 BT 参数 " + show_bt(b))
        z = self.zone(levels)
        if b > z.X:
            if self.lower_b:
                return self.lower_b(b)
            raise Outside("尚未处理的 BT 参数 " + show_bt(b))
        return z.to(b)

    def _to(self, y):
        if y <= sb.Y_TOP:
            return sb.to_BT(y, check=False, fast=False)
        levels = cnf.height(y)
        if levels == (1,):
            if self.lower_y:
                return self.lower_y(y)
            raise Outside("尚未处理的低段 Y 参数 " + plain_y.show_y(y))
        z = self.zone(levels)
        if y > z.end:
            if self.lower_y:
                return self.lower_y(y)
            raise Outside("尚未处理的 Y 参数 " + plain_y.show_y(y))
        return z.reverse(y)

    def from_BT(self, b, *, check=True):
        if check and not bt_standard(b):
            raise ValueError("需要标准 BT")
        try:
            return self.short.from_BT(b, check=False)
        except Outside:
            return self._from(b)

    def to_BT(self, y, *, check=True):
        y = tuple(y)
        if check and not wy.standard(y):
            raise ValueError("需要标准 Y 词")
        try:
            return self.short.to_BT(y, check=False)
        except Outside:
            return self._to(y)
