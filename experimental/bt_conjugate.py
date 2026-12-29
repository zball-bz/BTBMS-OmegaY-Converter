"""用 BT 表自身的有序付款实现 Y 记录升档。见 bt_conjugate.md。"""

from __future__ import annotations

from collections import Counter

from full import double_code as dc
from full import grades as gr
from full import template_self as sf
from full import template_weak as tw

from . import grade_gap as gp
from . import grade_gap_paths as paths
from . import graded_letters as g
from . import graded_static as ph
from . import pulse_caps as pc


def _edit(T, fn, stats):
    seen = {(e.column, e.slot): e.grade for e in paths.events(T)}

    def rec(f, old, live, prefix, start, offset=0):
        out = []
        for i, c in enumerate(f):
            x = start + i
            z = len(old)
            loc = prefix + (i + offset,)
            public = z == 0 or pc.active(c, live)
            stack = old + (x,)
            flags = live + (True if public else None,)
            fields = []
            for j, (p, h) in enumerate(c):
                d = 0
                while d < len(h) and h[d] == g.bare(z, z):
                    d += 1
                tail = h[d:]
                t = d + bool(tail)
                n = fn(t) - bool(tail) if public else d
                extra = None
                if (loc, j) in seen and fn(t + 1) > fn(t) + 1:
                    if tail or seen[loc, j] != t:
                        raise ArithmeticError("标记必须在相应的纯价上")
                    q = c[j + 1][0]
                    if q == p:
                        n = fn(t + 1) - 1
                        stats["replace"] += 1
                    else:
                        extra = old[q], (g.bare(x, x),) * (fn(t + 1) - 1)
                        stats["insert"] += 1
                if old[p] < 0:
                    raise ArithmeticError("有槽使用双宿主占位号")
                body = (
                    rec(
                        tail,
                        stack + (-1,) * d,
                        flags + (None,) * d,
                        loc + (j,),
                        x + 1 + n,
                        d,
                    )
                    if tail
                    else ()
                )
                fields.append((old[p], (g.bare(x, x),) * n + body))
                if extra is not None:
                    fields.append(extra)
            out.append(tuple(fields))
            old, live = stack, flags
        return tuple(out)

    return rec(T, (), (), (), 0)


class Lift:
    """一份整词内只用同一个升档函数。lift 方向为 BT→BT，不生成 Y。"""

    def __init__(self, fn, verify=True):
        self.fn = fn
        self.verify = verify
        self.stats = Counter()
        self.head_cache = {}
        self.values = {}

    def value(self, b):
        if b in self.values:
            return self.values[b]
        a = sf.ep.cnf(b, "bt")
        if isinstance(a, sf.ep.Atom):
            u = dc.encode(True, b, check=self.verify)
            out = dc.decode(True, self.word(u, False), check=self.verify)
        else:
            out = self.ordinary(b)
        self.values[b] = out
        return out

    def ordinary(self, u):
        a = sf.ep.cnf(u, "bt")
        return sf.ep.restore_cnf(
            a, "bt", {e: self.value(e) for e in set(sf.ep.leaves(a))}
        )

    def word(self, u, relative):
        def rec(a):
            h = a.head
            if relative:
                z = self.head(h)
                v = a.exponent
            else:
                leaves = sf.leaves(True, h)
                names = tuple(sf.epsilon(True, i) for i in range(len(leaves)))
                small = sf.rename(True, h, dict(zip(leaves, names)))
                z = sf.rename(
                    True,
                    self.head(small),
                    {i: self.value(e) for e, i in zip(leaves, names)},
                )
                v = self.ordinary(a.exponent)
            return dc.Node(z, tuple(rec(t) for t in a.children), v)

        return tuple(dc.pack(True, rec(dc.tree(True, d))) for d in u)

    def head(self, h):
        if h in self.head_cache:
            return self.head_cache[h]
        if not sf.stable(True, h):
            a = sf.lift(True, h)
            letters = self.word(a.word, True)
            high = tuple(self.head(f) for f in a.high)
            out = sf.unpack(True, sf.Lift(letters, a.old, high))
            self.stats["promote"] += 1
        else:
            a = g._decode(h)
            m = max((sf.index(True, e) + 1 for e in sf.leaves(True, h)), default=0)
            T = ph.inflate(a)
            U = _edit(T, self.fn, self.stats)
            old_m = g.bread(g._encode(T))
            local = g.bread(g._encode(U))
            realized = self.trees(old_m, local, m)
            newT = g._decode(g.bwrite(realized))
            raw = ph.deflate(newT)
            if self.verify:
                if ph.inflate(raw) != newT:
                    raise ArithmeticError("BT 升档后的物理反读失败")
                if g.bread(g._encode(newT)) != realized:
                    raise ArithmeticError("BT 升档的收费树反读失败")
            self.stats["stable"] += 1
            out = g._encode(raw)
        self.head_cache[h] = out
        return out

    def trees(self, x, y, m):
        if len(x) != len(y):
            raise ArithmeticError("公开树数量改变")
        return tuple(
            g.Tree(self.tip(a.tip, b.tip, m), self.packet(a.low, b.low, m))
            for a, b in zip(x, y)
        )

    def packet(self, a, b, m):
        if a.v != b.v:
            raise ArithmeticError("临时普通叶发生了变化")
        return g.Packet(self.trees(a.kids, b.kids, m), a.v)

    def tip(self, x, y, m):
        if x.k != y.k:
            raise ArithmeticError("首父改变")
        if x.k % 2:
            r, hi = x.core
            s, kids = y.core
            out = []
            bodies = [(z, t) for z, p in r if (t := g.split(p)[1]) != g.EMPTY]
            i = 0
            for z, p in s:
                n, v = g.split(p)
                if v != g.EMPTY:
                    if i == len(bodies) or bodies[i][0] != z:
                        raise ArithmeticError("非纯价序改变")
                    v = self.packet(bodies[i][1], v, m)
                    i += 1
                out.append((z, g.up(n, v)))
            if i != len(bodies):
                raise ArithmeticError("非纯件丢失")
            return g.Tip(x.k, (tuple(out), self.trees(hi, kids, m)))
        d, atoms = g.old.pack(True, x, m)
        values = {}
        for u, v in zip(tw.names(x.core), tw.names(y.core), strict=True):
            for p, q in zip(g.old.heads(u), g.old.heads(v), strict=True):
                values.setdefault(p, q)
                if values[p] != q:
                    raise ArithmeticError("同一实头在不同处被不同改写")
        updated = tuple(self.tip(p, values[p], m) for p in atoms)
        self.stats["duals"] += 1
        self.stats["high names"] += len(atoms)
        f = self.head(d)
        out = g.old.unroll(True, f, x.k, updated, m)
        if self.verify and g.old.pack(True, out, m) != (f, updated):
            raise ArithmeticError("已重写的高叶顺序不符")
        return out


def apply(b, increments, *, verify=True, stats=None):
    """以 (k,c) 表把记录 ≥k 的次数同步提高 c。b 是未压缩原生表。"""
    q = tuple(sorted(increments))
    if any(type(k) is not int or k < 2 or type(c) is not int or c < 0 for k, c in q):
        raise ValueError("升档次数至少 2，增量是非负整数")
    if verify and not g.bt_standard(b):
        raise ValueError("需要低于 M 的标准 BT")
    a = Lift(gp.expand(q), verify)
    out = a.value(b)
    if verify and not g.bt_standard(out):
        raise ArithmeticError("重写后的 BT 非标准")
    if stats is not None:
        stats.update(a.stats)
    return out


def action(code, increments, *, verify=True, stats=None):
    """输入、输出均为次数表。任意大次数只取一次较小的等价计算。"""
    from .grade_pair import shorten_b

    inc = tuple(sorted(increments))
    if any(type(k) is not int or k < 2 or type(c) is not int or c < 0 for k, c in inc):
        raise ValueError("分界须至少为 2，增量须为非负整数")
    seed, raw = shorten_b(code)
    old = gp.expand(raw)
    new = gp.expand(inc)
    values = [new(old(j)) for j in range(max(gp.b_levels(seed)) + 2)]
    end = 1
    first = []
    last = []
    for i in range(2, len(values)):
        width = values[i] - values[i - 1]
        end += 1
        if width > 1:
            first.append((i, 1))
            if width > 2:
                last.append((end, width - 2))
            end += 1
    b = gr.decode(seed, check=verify)
    q = apply(b, first, verify=verify, stats=stats) if first else b
    return gp.move_bt(gr.encode(q, check=False), gp.expand(last))


class Prototype:
    """固定 Y 记录形后，只做一次两系统间的换算，保留任意次数间隔。"""

    def __init__(self, y):
        from full import grade_order_y as rec

        from . import grade_pair as pair

        a = rec.encode(tuple(y))
        self.levels = sorted(pair.levels(a))
        self.parameters = tuple(
            b - a - 1 for a, b in zip(self.levels[1:], self.levels[2:])
        )
        self.table = rec.move(a, {k: i for i, k in enumerate(self.levels)})
        self.seed = pair.fill(self.table)
        self.code = gr.encode(g.predict(self.seed), check=False)

    def increments(self, x):
        from .gap_family import _point

        return tuple(
            (i, v) for i, v in enumerate(_point(x, len(self.parameters)), 2) if v
        )

    def y(self, x):
        from full import grade_order_y as rec

        return rec.restore(rec.move(self.table, gp.expand(self.increments(x))))

    def bt(self, x, stats=None):
        return action(self.code, self.increments(x), stats=stats)
