"""任意静态行、带组头和公共根的相对算法。论证见 chain_charged.md。"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from full import normal_y as ny
from full import ordinal_y as oy
from full import static_y as sy
from full import theta_y as ty
from full import weak_y as wy
from full.embedding import bt_standard
from low import bridge, plain_y
from low import static_norm as st
from low.native_bt import bt_step, show_bt

from . import cnf_upper as cnf
from .chain_balance import HEAD, PLAIN, ROOT
from .chain_lift import Outside, Point, _unplant, move
from .chain_splice import MARK, Splice, append

FEEDBACK = "H"


@dataclass(frozen=True)
class Repetitions:
    copies: int
    tails: tuple = ()


def feedback(role):
    return role == FEEDBACK or isinstance(role, (int, Repetitions))


def stem(p):
    return append(p.b) + (((len(p.b), ()), (0, ())),)


def charge(base, h):
    u = len(base) - 1
    c = tuple(a or ((u + 1, ()),) for a in move(h, u + 2))
    return base + (((u, c),),)


@lru_cache(maxsize=512)
def top(levels):
    p = Point.at(levels)
    u = len(p.b) + 3
    t = stem(p) + (((u, (((u + 1, ()), (0, ())),)),),)
    if not bt_standard(t):
        raise Outside("序数行的自回填上端不标准")
    return t, ny.normalize(ty.strong(p.y) + MARK + (6, 11, 16, 18))


def unhost(h, i):
    return tuple(() if c == ((i, ()),) else move((c,), -i - 1)[0] for c in h)


def cut(base, b, expose=0):
    """首根 0 只保留为公共 q。闭高度用去掉宿主的真实 BT 词。"""
    names = {0: 0}
    cols = [()]
    roles = [ROOT]
    i = len(base)
    while i < len(b):
        c = b[i]
        if not c or c[0][0] == 0:
            t = append(b[:i])
            if t != b[: len(t)]:
                if not b < t:
                    raise Outside("未完成自名段超过实际上端")
                break
            names = {0: 0, i: len(cols)}
            cols.append(((0, ()), (0, ())))
            roles.append(HEAD)
            i = len(t)
            continue
        z = c[0][0]
        if z not in names:
            raise Outside(("可见位置已经封闭", i))
        names = {j: k for j, k in names.items() if j <= z}
        if len(c) == 1 and not c[0][1]:
            v, end = _unplant(b, z, i)
            if not v:
                raise Outside("需要非空弱块")
            cols.append(((names[z], ()),))
            roles.append(v)
            del names[z]
            i = end
            continue
        if any(
            j not in names
            or (roles[names[j]] == HEAD and (r or h))
            or (
                feedback(roles[names[j]])
                and (
                    (expose > 0 and r >= expose)
                    or (h and expose not in (-3, -4, -5, -6))
                )
            )
            for r, (j, h) in enumerate(c)
        ):
            raise Outside(("付款越过组头", i))
        names[i] = len(cols)
        cols.append(tuple((names[j], unhost(h, i)) for j, h in c))
        if expose and i + 1 < len(b) and b[i + 1] == ((i, (((i + 1, ()), (0, ())),)),):
            if expose > 0 and (len(c) != 2 or any(h for _, h in c) or c[1][0] != 0):
                raise Outside("回填点尚非两行公共根列")
            end = i + 2
            if expose == -2:
                while end < len(b) and b[end] == ((i, (((end, ()),),)),):
                    end += 1
            if expose == -6:
                tails = []
                end = i + 1
                while end < len(b) and b[end] == ((i, (((end, ()), (0, ())),)),):
                    k = end
                    end += 1
                    if end < len(b) and b[end] == ((k, ()),):
                        v, end = _unplant(b, k, end)
                    else:
                        v = ()
                    tails.append(v)
                roles.append(Repetitions(len(tails), tuple(tails)))
            elif expose == -5:
                while end < len(b) and b[end] == ((i, (((end, ()), (0, ())),)),):
                    end += 1
                roles.append(Repetitions(end - i - 1))
            else:
                roles.append(FEEDBACK if end == i + 2 else end - i - 2)
            i = end
        else:
            roles.append(PLAIN)
            i += 1
    return tuple(cols), tuple(roles), i


def public(g, roles):
    wide = any(isinstance(t, Repetitions) for t in roles)
    if not st.ordered(g):
        raise Outside("静态表没有通过父槽回读")
    a = st.rows(g)
    levels = {(), st.ONE, st.ONE * 2}
    for i, col in enumerate(a[1:], 1):
        expected = st.ONE * (
            2 if roles[i] in (HEAD, PLAIN) or feedback(roles[i]) else 1
        )
        if col[0] != expected:
            raise Outside(("公共根强度错误", i, col[0]))
        if not wide and feedback(roles[i]) and st.top(col) > (((),),):
            raise Outside("回填头自身超过 ω")
        if not wide and any(
            feedback(roles[j]) and v > (((),),) for j, v in enumerate(col)
        ):
            raise Outside("回填头接触超过 ω")
        for v in col:
            levels.update(v[:j] for j in range(1, len(v) + 1))
    levels = sorted(levels)
    index = {s: j for j, s in enumerate(levels)}
    graph = []
    tags = list(roles)
    i = 0
    while i < len(a):
        col = a[i]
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
        if tags[i] is PLAIN or feedback(tags[i]):
            bound = 1 if side else h + 1
            if bound < len(levels):
                s = levels[bound]
                end = st.end(a, i, s)
                if side and feedback(tags[i]):
                    if end > i:
                        a = st.split(a, i, st.ONE, end)
                    else:
                        a = st.paste(a, i + 1, a[: i + 1] + (a[i] + (st.ONE,),))
                    tags.insert(i + 1, tags[i])
                    tags[i] = PLAIN
                elif end > i:
                    if not wide and feedback(tags[i]) and any(s):
                        raise Outside("回填头需要非有限分列")
                    old = a
                    a = st.split(a, i, s, end)
                    if feedback(tags[end]):
                        # 回填头后面还有私列，原可见末位不作末列修正。
                        a = (
                            a[: end + 1]
                            + (st.copy(a, i, i + 1, old[end]),)
                            + a[end + 2 :]
                        )
                    tags.insert(i + 1, tags[i])
        i += 1
    return a, tuple(graph), tuple(tags), levels


def materialize(y0, cols, roles, read):
    a, graph, tags, levels = public(cols, roles)
    roots = [(-1,)]
    for ps, _ in graph[1:]:
        roots.append(
            tuple(a if len(roots[a]) == r else roots[a][r] for r, a in enumerate(ps))
        )
    vals = {0: (2, 1)}
    raw = list(ty.strong(y0))

    def attached(owner, value, h):
        offset = 2 * value - vals[owner][0] - 1
        raw.extend(offset + x for x in sy.payload(read(h)))

    for i in range(1, len(graph)):
        ps, side = graph[i]
        if tags[i] == HEAD:
            if ps != (0, 0) or side:
                raise ArithmeticError("组头被改动")
            vals[i] = (4, 2, 1)
            raw.extend(MARK)
        elif feedback(tags[i]):
            if len(ps) < 2 or side:
                raise ArithmeticError("反馈组头被改变")
            r = [1]
            for j in reversed(range(len(ps))):
                r.append(r[-1] + vals[ps[j]][j])
            vals[i] = tuple(reversed(r))
            m = r[-1]
            v = 2 + sum(r)
            k = 2 * v - m
            raw.append(m)
            if isinstance(tags[i], Repetitions) and tags[i].tails:
                for t in tags[i].tails:
                    raw.extend((v, k, k + 2))
                    if t:
                        raw.extend(v + x for x in oy.thin(read(t)))
            else:
                raw.extend(
                    (v, k, k + 2)
                    * (tags[i].copies if isinstance(tags[i], Repetitions) else 1)
                )
            if isinstance(tags[i], int):
                raw.extend((v,) * tags[i])
        elif tags[i] is PLAIN:
            c = [1 + int(side)]
            for r in reversed(range(len(ps))):
                c.append(c[-1] + vals[ps[r]][r])
            vals[i] = tuple(reversed(c))
            raw.append(c[-1])
            h = levels[len(ps)][-1]
            if side:
                attached(ps[0], c[-1], h)
            elif h:
                owner = roots[i][-1]
                start = st.child(a, i, owner)
                if i + 1 == len(graph) or not a[i + 1][start]:
                    v = 2 + sum(vals[owner])
                    raw.append(v)
                    attached(owner, v, h)
        else:
            if side or len(ps) != 1:
                raise ArithmeticError("封闭块出现高行")
            m = vals[ps[0]][0]
            raw.extend(x + m for x in oy.thin(read(tags[i])))
    return tuple(raw)


class Charged(Splice):
    expose = 0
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
        cols, roles, i = cut(p.b, b, self.expose)
        word = ny.normalize(materialize(p.y, cols, roles, self._from))
        if not sy.fixed(word):
            raise ArithmeticError("完整记账不是共同不动点")
        if i == len(b):
            return word
        return self._local(Point(p.levels, word, b[:i])).to(b)

    def _to(self, y):
        if y < (1, 3, 9):
            return super()._to(y)
        levels = cnf.height(y)
        if y <= self.before.zone(levels).end:
            return self.before.to_BT(y, check=False)
        b, v = self.ceiling(levels)
        if y > v:
            if self.lower_y:
                return self.lower_y(y)
            raise Outside("Y 参数尚无算法 " + plain_y.show_y(y))
        if y == v:
            return b
        try:
            return bridge._locate(b, y, bt_step, self._from)
        except Outside:
            if self.expose > -5:
                raise
            # 一个大上界经过的实参可能在未知的低段。改用已知较近的上界。
            from . import (
                chain_crossing,
                chain_firstomega,
                chain_many,
                chain_reentry,
                chain_repeat_h,
            )

            choices = [
                (top, Charged),
                (chain_reentry.top, chain_reentry.Reentry),
                (chain_many.top, chain_many.Many),
                (chain_repeat_h.top, chain_repeat_h.Repeated),
                (chain_firstomega.top, chain_firstomega.FirstOmega),
                (chain_crossing.top, chain_crossing.Crossing),
            ]
            for upper, algorithm in choices:
                t, v = upper(levels)
                if y <= v:
                    try:
                        t = (
                            t
                            if y == v
                            else algorithm(self.lower_y, self.lower_b)._to(y)
                        )
                        if self._from(t) == y:
                            return t
                    except Outside:
                        continue
            raise


def test():
    c = Charged()
    for seq in ((1, 0), (1, 1), (2,), (2, 1, 0), (3, 2, 0, 0)):
        p = Point.at(seq)
        b, y = top(seq)
        print(plain_y.show_y(y), "↔", show_bt(b))
        assert c.from_BT(b) == y and c.to_BT(y) == b
        base = ty.strong(p.y) + MARK + (6, 11)
        w = base + (16, 18)
        prev = ()
        for j in range(5):
            t = bt_step(b, j)
            z = wy.step(w, j, check=False)
            v = c.from_BT(t)
            assert prev < v < ny.normalize(z)
            if j:
                assert t == charge(stem(p), bt_step(b, j - 1))
                assert z == base + tuple(x + 15 for x in wy.step(w, j - 1, check=False))
            assert c.to_BT(v) == t
            prev = ny.normalize(z)
        assert c.from_BT(charge(stem(p), ((), ()))) == ny.normalize(base + (16,))


if __name__ == "__main__":
    test()
