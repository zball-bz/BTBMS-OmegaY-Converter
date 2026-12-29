"""同根开高上的直接树叶可带弱尾。末叶孤立时可再向最初的空根付一裸。"""

from dataclasses import dataclass

from experimental import direct_words as dt
from experimental import lifted_tree as lt
from full import grades as gr
from full import ordinal_y as oy
from full import weak_y as w
from full.graft_y import thin_power, thin_standard


def legal(t, v=()):
    prev = ()
    high = ()
    for i, (W, F, U) in enumerate(t):
        if (
            not W
            or W <= v
            or any(type(k) is not int or k < 0 for k in W)
            or any(a < b for a, b in zip(W, W[1:]))
        ):
            return False
        if i and t[i - 1] < t[i]:
            return False
        if W != prev:
            high = t[:i]
        if F > high or F and U or not legal(F, W):
            return False
        prev = W
    return True


def lastrow(t):
    while t[-1][1]:
        t = t[-1][1]
    return t[-1]


def owners(t, d, a, p, ctrl, out):
    # 已有初始开高列，当前母点为 ctrl，p 是真正早号。
    for W, F, U in t:
        y = len(out) + 2
        fees = lt.prefee(d, a, p, y)
        tail = tuple((k, ()) for k in W)
        if not F and W[-1]:
            tail = tail[:-1] + ((W[-1] - 1, (((y, gr.BARE),),)),)
            if a and W == (a + 1,):
                fees = fees[:1]
        out.append(tuple((ctrl, h) for h in fees + tail))
        if F:
            owners(F, d, a, p, y, out)
        elif U:
            b = gr.encode(U, check=False)
            out.extend(c or ((y, gr.BARE),) for c in gr._move(b, lambda i: i + y + 1))


def Yemit(c, attach, x, v, t):
    if not t:
        return
    a, j, k, level = dt.split(v, tuple((W, F) for W, F, _ in t))
    Yemit(c, attach, x, v, t[:j])
    if k > j:
        b = dt.child(c, x, level)
        Yemit(c, attach, b, a, t[:k])
    for W, F, U in t[k:]:
        b = dt.child(c, x, level)
        if F:
            Yemit(c, attach, b, a, F)
        elif U:
            attach[b] = thin_power(U)[1:]


def fromB(d, a, forest):
    def rec(x, lo, stop):
        rows = []
        j = lo
        while j < stop:
            y = j + 2
            c = forest[j]
            if len(c) < 2 or c[0][0] != x:
                raise ValueError("需要完整同父段")
            head = 1 + int(bool(a) and len(c) > 2)
            W = tuple(k + int(bool(h)) for _, (k, h) in c[head:])
            high = j + 1
            while high < stop and forest[high] and forest[high][0][0] >= y:
                high += 1
            F = ()
            U = ()
            if high > j + 1:
                if forest[j + 1] == ((y, gr.BARE),):
                    cut = tuple(
                        () if r == ((y, gr.BARE),) else r for r in forest[j + 1 : high]
                    )
                    if any(p < y + 1 for r in cut for p, h in r):
                        raise ValueError("弱尾跨出自身")
                    U = gr.decode(gr._move(cut, lambda p: p - y - 1), check=True)
                else:
                    F = rec(y, j + 1, high)
            rows.append((W, F, U))
            j = high
        return tuple(rows)

    return rec(2, 1, len(forest))


def fromY(y):
    vals = list(y[:6])
    labels = {}
    i = 6
    while i < len(y):
        x = len(vals)
        n = y[i]
        vals.append(n)
        i += 1
        if i < len(y) and y[i] == n + 1:
            stop = i + 1
            while stop < len(y) and y[stop] > n:
                stop += 1
            thin = (1,) + tuple(p - n + 1 for p in y[i:stop])
            if not thin_standard(thin):
                raise ValueError("非规范薄参数")
            labels[x] = oy.log_omega(thin)
            i = stop
    c = w.encode(tuple(vals), check=False)
    a = w.degree(c[5][1])
    kids = [[] for _ in vals]
    for i in range(6, len(c)):
        p = w.bad_root(c[i])
        if p < 5 or p in labels or w.root(c[i][p]) != p or len(c[i][p]) != 2:
            raise ValueError("后体不满足直付条件")
        kids[p].append((w.degree(c[i][p]), i))

    def rec(x, v):
        rows = ()
        for k, i in kids[x]:
            a = dt.digits(v, k)
            F = rec(i, a)
            H = tuple(r for r in rows if r[0] > a)
            if F > H:
                if H != rows or F[: len(H)] != H:
                    raise ValueError("不能合并非前段")
                rows = F
            else:
                rows += ((a, F, labels.get(i, ())),)
        return rows

    return a, rec(5, ())


@dataclass(frozen=True)
class Package:
    d: int
    first: int
    rows: tuple
    cross: bool = False

    def __post_init__(self):
        if (
            type(self.d) is not int
            or type(self.first) is not int
            or not 0 <= self.first <= self.d
        ):
            raise ValueError("需要 0≤first≤d")
        if (
            not self.rows
            or not legal(self.rows)
            or self.rows[0][0] > ((self.first or self.d) + 1,)
        ):
            raise ValueError("带参数记录无效")
        if self.cross and lastrow(self.rows)[2]:
            raise ValueError("转父时最后一叶不能已带弱尾")

    def compact(self):
        out = list(lt.diag.height(1, 0, self.d, (), 0, self.first)[1])
        owners(self.rows, self.d, self.first, 0, 2, out)
        if self.cross:
            out.append(((1 + len(out), gr.BARE), (0, gr.BARE)))
        return ((), ((0, (self.d, tuple(out))),))

    def raw(self):
        c = list(w.encode(lt.ybase(self.d, self.first), check=False))
        att = {}
        Yemit(c, att, 5, (), self.rows)
        y = w.decode(tuple(c), check=False)
        out = []
        for i, n in enumerate(y):
            out.append(n)
            out.extend(n + z - 1 for z in att.get(i, ()))
        if self.cross:
            out.append(out[-1] + 2)
        return tuple(out)

    def at(self, bside, check=True):
        if bside:
            return gr.decode(self.compact(), check=check)
        out = lt.diag.ol.standard(self.d)[:4] + self.raw()[1:]
        if check and not w.standard(out):
            raise ValueError("未通过冠后标准性")
        return out

    def map(self, convert):
        def rec(rows):
            return tuple(
                (W, rec(F), tuple(convert(E)) if E else ()) for W, F, E in rows
            )

        return Package(self.d, self.first, rec(self.rows), self.cross)

    @classmethod
    def read(cls, bside, t, check=True):
        t = tuple(t)
        if bside:
            if len(t) != 2 or t[0] or len(t[1]) != 1:
                raise ValueError("需要单根单槽")
            d, h = gr.encode(t, check=check)[1][0][1]
            if len(h) < 2 or len(h[0]) not in (2, 3):
                raise ValueError("开头不合第二层")
            a = h[0][2][1][0] if len(h[0]) == 3 else 0
            cross = h[-1] == ((len(h), gr.BARE), (0, gr.BARE))
            rows = fromB(d, a, h[:-1] if cross else h)
        else:
            if len(t) < 10 or type(t[1]) is not int or t[1] < 3:
                raise ValueError("需要至少十位")
            d = t[1] - 3
            cross = t[-1] == t[-2] + 2
            if cross:
                last = w.encode((1,) + t[4:], check=False)[-1]
                cross = last[1] == w.extend((), 1, 0) and all(
                    h <= w.extend((), 0, 0) for h in last[2:]
                )
            a, rows = fromY((1,) + t[4 : -1 if cross else None])
        obj = cls(d, a, rows, cross)
        if obj.at(bside, check) != t:
            raise ValueError("不合开高弱尾形状")
        return obj


def plain(z, cross=False):
    def rec(t):
        return tuple((W, rec(F), ()) for W, F in t)

    return Package(z.d, z.first, rec(z.rows), cross)


def cross(t):
    p = Package(t.d, t.first, ((t.row, (), ()),), True)
    return p.at(False), p.at(True)


def translate(t, bside=False, convert=None, *, check=True):
    def missing(_):
        raise ValueError("需先有叶材料的换侧")

    obj = Package.read(bside, t, check)
    new = obj.map(convert or missing)
    return new.at(not bside, check)
