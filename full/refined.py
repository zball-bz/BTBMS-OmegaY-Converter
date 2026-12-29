"""在给定输入上相交对角区间、实头区间与静态表的两个切口。"""

from __future__ import annotations

from functools import lru_cache

from experimental import coordinates as co
from experimental import enrich_closed as band
from experimental.direct_closure import Between, Pair, hit
from full.embedding import bt_standard
from full.fan import Inconsistent
from full.weak_y import standard
from low import bridge as io


def render(x):
    return {"y": io.show_y(x.y), "bt": io.show_bt(x.b)}


def parse(d):
    return Pair(io.parse_y(d["y"]), io.parse_bt(d["bt"]))


def validate(z):
    if not standard(z.y) or not bt_standard(z.b):
        raise Inconsistent("相交所得端点未通过原生标准性检验")
    return z


def fixed(z):
    """P(T) 的向下截断在两侧取同一实际秩。"""
    return Pair(band.fixed_floor(False, z.y), band.fixed_floor(True, z.b))


def ordered(pairs):
    data = tuple(sorted(set(pairs), key=lambda p: p.y))
    if any(a.y >= b.y or a.b >= b.b for a, b in zip(data, data[1:])):
        raise Inconsistent("独立求得的实头截断次序不一致")
    return data


class Landmarks:
    # 不假定从一个输入算出的有限起点表等于从另一个输入算出的表。
    def __iter__(self):
        return iter(())

    @lru_cache(maxsize=512)
    def coarse(self, bt, t):
        if not t:
            return hit(Pair((), ()))
        r = co._locate(bt, t, False)
        a = validate(parse(r["lower"]))
        if r["exact"]:
            if a.at(bt) != t:
                raise Inconsistent("原分界的精确命中没有复原输入")
            return hit(a)
        b = validate(parse(r["upper"]))
        if not a.at(bt) < t < b.at(bt):
            raise Inconsistent("原分界没有夹住输入")
        return Between(a, b, False)

    def exact_landings(self, bt, t):
        """另求当前外名幂和闭字母的两个相邻端点。"""
        from full import packet_intervals as pi
        from full.calibrated import locate
        from experimental import deep_heads as dh, root_powers as rp

        if not t:
            return
        pos, exact = locate(bt, t, check=False)
        if exact or len(pos.levels) != 1 or pos.levels[0] == 0 or pos.copies > 1:
            return
        d = pos.levels[0] - 1

        def point(fn):
            return Pair(fn(False), fn(True))

        def neighbors(v):
            ans = self.coarse(bt, v)
            yield ans.lower
            yield ans.lower.add(pi_one) if ans.exact else ans.upper

        pi_one = Pair((1,), ((),))
        if pos.copies:
            if dh.first(bt, d) <= t < dh.root(bt, d):
                a, _ = dh.floor(bt, d, t, verify=False)
                if not a < t:
                    return
                for z in neighbors(a):
                    if z.y < dh.root(False, d):
                        yield point(lambda k: dh.build(k, d, (z.at(k),), verify=False))
            return
        j = pi.boundary(bt, d, t)
        if j < 0:
            return
        yield point(lambda k: rp.limit(k, d))
        if j > 0:
            return
        a, _ = pi.floor(bt, d, t)
        first = None
        for z in neighbors(a):
            if z.at(bt) == a:
                first = z
            if z.y and z.y < rp.limit(False, d):
                yield point(lambda k: pi.build(k, d, z.at(k)))
        if first is None:
            return
        successor = pi.build(bt, d, a + pi.unit(bt))

        def cluster(n):
            return point(lambda k: pi.build(k, d, first.at(k), n.at(k)))

        v = pi.material(bt, d, a, t)
        if v is None:
            yield cluster(Pair((), ()))
            return
        for z in neighbors(v[0]):
            if z.at(bt) < successor:
                yield cluster(z)

    def around(self, bt, t):
        if not t or band.fixed_floor(bt, t) != t:
            return ()
        z = self.coarse(bt, t)
        data = ordered(
            fixed(q) for q in {z.lower, z.upper, *self.exact_landings(bt, t)}
        )
        return tuple(validate(a) for a in data if a.y)


def solve(bt, t):
    """返回相交后的一对严格界，或一个等秩答案。"""
    if not (bt_standard if bt else standard)(t):
        raise ValueError("输入须为域内的标准项")
    hints = Landmarks()
    try:
        a = hints.coarse(bt, t)
        if a.exact:
            return a
        b = band.vicinity(t, bt, anchors=hints)
        joint = ordered(
            (
                a.lower,
                a.upper,
                b.lower,
                b.upper,
                *map(validate, hints.exact_landings(bt, t)),
            )
        )
        for p in joint:
            if p.at(bt) == t:
                return hit(p)
        lo = max((p for p in joint if p.at(bt) < t), key=lambda p: p.y)
        hi = min((p for p in joint if t < p.at(bt)), key=lambda p: p.y)
        return Between(lo, hi, False, b.gap)
    finally:
        hints.coarse.cache_clear()


def report(op, text):
    bt = op == "cut-bt"
    t = (io.parse_bt if bt else io.parse_y)(text)
    z = solve(bt, t)
    a, b = render(z.lower), render(z.upper)
    table = "y" if bt else "bt"
    status = "双向公式给出的实际等秩项" if z.exact else "按已知分界和闭包截断求得严格界"
    return dict(
        mode=op,
        status=status,
        lower=a,
        upper=b,
        exact=z.exact,
        result=a[table] if z.exact else f"{a[table]}  <  对应项  <  {b[table]}",
    )
