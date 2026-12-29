"""把 [z^[x,0]] 作为可见的自回填列，允许它的底子树返回早祖先。见 chain_open.md。"""

from __future__ import annotations

from functools import lru_cache

from full import normal_y as ny
from full import ordinal_y as oy
from full import static_y as sy
from full import theta_y as ty
from full import weak_y as wy
from full.embedding import bt_standard
from low import plain_y
from low import static_norm as st
from low.native_bt import bt_step, show_bt

from . import chain_charged as c
from . import cnf_upper as cnf
from .chain_balance import HEAD, PLAIN, ROOT
from .chain_lift import Outside, Point, _unplant
from .chain_splice import MARK, append

TOKEN = "K"
# 独立非零 BT 词的第一列必为空，因此此码严格大于全部真实指数。
OMEGA_EXP = (((0, ()),),)
OMEGA = (OMEGA_EXP,)


@lru_cache(maxsize=512)
def top(levels):
    b, _ = c.top(levels)
    p = Point.at(levels)
    v = len(b) - 1
    t = b + (((v, ()), (v - 1, ()), (v - 1, ())),)
    if not bt_standard(t):
        raise Outside("自回填列第二行接触上端不标准")
    return t, ny.normalize(ty.strong(p.y) + MARK + (6, 11, 16, 18, 15))


def cut(base, b):
    names = {0: 0}
    cols = [()]
    roles = [ROOT]
    i = len(base)
    while i < len(b):
        d = b[i]
        if not d or d[0][0] == 0:
            nxt = append(b[:i])
            if b[: len(nxt)] != nxt:
                if b >= nxt:
                    raise Outside("未完成组超过组上端")
                break
            names = {0: 0, i: len(cols)}
            cols.append(((0, ()), (0, ())))
            roles.append(HEAD)
            i = len(nxt)
            continue
        q = d[0][0]
        if q not in names:
            raise Outside(("被引用位置已封闭", i, q))
        names = {j: r for j, r in names.items() if j <= q}
        if len(d) == 1 and not d[0][1]:
            t, end = _unplant(b, q, i)
            cols.append(((names[q], ()),))
            roles.append(t)
            del names[q]
            i = end
            continue
        if any(
            j not in names or (roles[names[j]] in (HEAD, TOKEN) and (k or h))
            for k, (j, h) in enumerate(d)
        ):
            raise Outside(("高行触及组头或回填列", i))
        names[i] = len(cols)
        if d == ((q, (((i, ()), (0, ())),)),):
            cols.append(((names[q], OMEGA_EXP),))
            roles.append(TOKEN)
        else:
            entries = tuple((names[j], c.unhost(h, i)) for j, h in d)
            if any(h and h[0] for _, h in entries):
                raise Outside(("非闭高度", i))
            cols.append(entries)
            roles.append(PLAIN)
        i += 1
    return tuple(cols), tuple(roles), i


def enclosure(a, p, allow_crossing=False):
    """p 的全部自回填直接孩子及其底子树的末位。"""
    j = p + 1
    while j < len(a) and a[j][p] == OMEGA:
        f = j
        j += 1
        while j < len(a) and a[j][f]:
            if a[j][f] != st.ONE or (not allow_crossing and a[j][p] > st.top(a[p])):
                raise Outside(("回填列出现高行穿越", p, f, j))
            j += 1
    return j - 1


def split(a, tags, p, s, last, end):
    if last == p:
        tags.insert(p + 1, PLAIN)
        return st.split(a, p, s, end)
    v = last + 1
    t = a[:v] + (a[p] + (s,) + ((),) * (last - p),)
    t += tuple(st.copy(t, p, v, c0) for c0 in a[p + 1 : end])
    t += (st.corrected(t, p, v, a[end], s),)
    tags[v:v] = tags[p : last + 1]
    return st.paste(a, end + 1, t)


def public(g, roles, allow_crossing=False):
    if not st.ordered(g):
        raise Outside("有限支出与自回填列构成的表无序")
    a = st.rows(g)
    levels = {(), st.ONE, st.ONE * 2}
    for i, col in enumerate(a[1:], 1):
        if roles[i] == TOKEN:
            if st.top(col) != OMEGA or roles[g[i][0][0]] is not PLAIN:
                raise Outside("回填列必须依附于普通点")
        elif st.top(col) >= OMEGA:
            raise Outside("普通位置达到不可数强度")
        if col[0] != st.ONE * (2 if roles[i] in (HEAD, TOKEN, PLAIN) else 1):
            raise Outside("公共根强度不合格")
        for v in col:
            if v != OMEGA:
                levels.update(v[:j] for j in range(1, len(v) + 1))
    levels = sorted(levels)
    index = {x: j for j, x in enumerate(levels)}
    graph = []
    tags = list(roles)
    i = 0
    while i < len(a):
        col = a[i]
        if tags[i] == TOKEN:
            p = st.last(col, OMEGA)
            graph.append(((p,) * (len(graph[p][0]) + 1), True))
            i += 1
            continue
        h = index[st.top(col)]
        ps = []
        for j in reversed(range(i)):
            ps.extend([j] * (index[col[j]] - len(ps)))
            if len(ps) == h:
                break
        side = bool(
            h and levels[h][-1] and ps[0] == ps[-1] and len(graph[ps[0]][0]) == h - 1
        )
        graph.append((tuple(ps), side))
        if tags[i] is PLAIN:
            last = enclosure(a, i, allow_crossing)
            bound = 1 if side else h + 1
            if bound < len(levels):
                s = levels[bound]
                end = st.end(a, i, s)
                cross = any(
                    st.top(a[i]) < a[j][i] < OMEGA for j in range(i + 1, last + 1)
                )
                if cross or end > last or side and end > i:
                    a = split(a, tags, i, s, i if side or cross else last, end)
        i += 1
    if not st.check(a):
        raise ArithmeticError("分列结果未通过有序性")
    return a, tuple(graph), tuple(tags), levels


def materialize(y0, cols, roles, read, allow_crossing=False):
    a, graph, tags, levels = public(cols, roles, allow_crossing)
    roots = [(-1,)]
    for ps, _ in graph[1:]:
        roots.append(
            tuple(p if len(roots[p]) == j else roots[p][j] for j, p in enumerate(ps))
        )
    vals = {0: (2, 1)}
    raw = list(ty.strong(y0))

    def attach(p, v, h):
        raw.extend(2 * v - vals[p][0] - 1 + x for x in sy.payload(read(h)))

    for i in range(1, len(graph)):
        ps, side = graph[i]
        if tags[i] == HEAD:
            if ps != (0, 0) or side:
                raise ArithmeticError("组头被改动")
            vals[i] = (4, 2, 1)
            raw.extend(MARK)
        elif tags[i] in (PLAIN, TOKEN):
            r = [1 + int(side)]
            for j in reversed(range(len(ps))):
                r.append(r[-1] + vals[ps[j]][j])
            vals[i] = tuple(reversed(r))
            v = r[-1]
            raw.append(v)
            if tags[i] == TOKEN:
                w = 2 * v - vals[ps[0]][0]
                raw.extend((w, w + 2))
                continue
            h = levels[len(ps)][-1]
            if side:
                attach(ps[0], v, h)
            elif h:
                owner = roots[i][-1]
                start = st.child(a, i, owner)
                if i + 1 == len(graph) or not a[i + 1][start]:
                    add = 2 + sum(vals[owner])
                    raw.append(add)
                    attach(owner, add, h)
        else:
            if side or len(ps) != 1:
                raise ArithmeticError("弱块变成多行")
            v = vals[ps[0]][0]
            raw.extend(v + x for x in oy.thin(read(tags[i])))
    return tuple(raw)


class Open(c.Charged):
    expose = -7
    allow_crossing = False
    ceiling = staticmethod(top)

    def _from(self, b):
        if b < cnf.left((1, 0)):
            return super()._from(b)
        p = Point.at(cnf.bt_height(b, check=False))
        if b <= append(p.b):
            return self.before.from_BT(b, check=False)
        t, y = self.ceiling(p.levels)
        if b > t:
            if self.lower_b:
                return self.lower_b(b)
            raise Outside("BT 参数尚无算法 " + show_bt(b))
        if b == t:
            return y
        cols, roles, i = cut(p.b, b)
        word = ny.normalize(
            materialize(p.y, cols, roles, self._from, self.allow_crossing)
        )
        if not sy.fixed(word):
            raise ArithmeticError("完整记账不是共同不动点")
        if i == len(b):
            return word
        return self._local(Point(p.levels, word, b[:i])).to(b)


def test():
    conv = Open()
    for seq in ((1, 0), (1, 1), (2,), (2, 1, 0), (3, 2, 0, 0)):
        p = Point.at(seq)
        b, y = top(seq)
        print(plain_y.show_y(y), "↔", show_bt(b))
        assert conv.to_BT(y) == b and conv.from_BT(b) == y
        root = ty.strong(p.y) + MARK + (6, 11, 16, 18)
        for d in (14, 15):
            t = b if d == 15 else b[:-1] + (b[-1][:-1],)
            for n in range(4):
                u = bt_step(t, n)
                v = wy.step(root + (d,), n, check=False)
                a = conv.from_BT(u)
                assert a == ny.normalize(v), (a, ny.normalize(v))
                assert conv.to_BT(a) == u


if __name__ == "__main__":
    test()
