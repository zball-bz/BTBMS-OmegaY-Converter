"""同根开高直接树上的两侧邻界和缺口下端。先按给定 d 及首笔定位。"""

from dataclasses import dataclass
from functools import lru_cache

from experimental import direct_bounds as db
from experimental import direct_words as dt
from experimental import lifted_tree as lt
from full import grades as gr
from full import weak_y as w
from full.embedding import bt_standard


@dataclass(frozen=True)
class Point:
    yword: tuple
    bword: tuple
    offset: int | None = None
    tree: object = None

    def at(self, bside):
        return self.bword if bside else self.yword

    def y(self):
        return self.yword

    def bt(self):
        return self.bword


def direct(t):
    return Point(t.y(), t.bt(), None, t)


@dataclass(frozen=True)
class Interval:
    source: tuple
    bside: bool
    below: Point | None
    above: Point | None

    @property
    def exact(self):
        return self.below is not None and self.below == self.above

    def convert(self):
        if not self.exact:
            raise ValueError("只取到邻界，未命中等秩点")
        return self.below.at(not self.bside)


@lru_cache(maxsize=4096)
def pole(d, a, rows):
    # 末叶在非根母点付最低的直接单对。
    u = dt.Direct(rows)
    edges = db._edges(u)
    q, k = edges[-1]
    if not q or k:
        raise ValueError("不产生缺口上确界")
    old = db._tree(edges[:-1])
    A = lt.LiftedTree(d, old.rows, a)
    y = A.y()
    y = y + (y[8 + q] + 1,)
    # 把原直接树的重复块索引搬到第二层。新的末裸没有额外的 K。
    lo = db._limit(u)
    p = lo.b[-1][0][0]
    before = dt.read(lo.b[:-1], True)
    if before is None:
        raise ArithmeticError("周期起点不是直接树")
    B = lt.LiftedTree(d, before.rows, a).compact()
    _, h = B[1][0][1]
    b = gr.decode(((), ((0, (d, h + (((p + 2, gr.BARE),),))),)))
    return Point(y, b, lo.offset)


def ceiling(d, a=0):
    k = (a or d) + 1
    return pole(d, a, (((k, 0), ()),))


def upper_y(d, a, t):
    lim = (a or d) + 1
    cols = w.encode((1,) + t[4:], check=False)
    edges = ()
    best = None
    for j, c in enumerate(cols[6:], 6):
        match = None
        for p in db._candidates(edges):
            i = p + 5
            if any(c[i + 1 :]):
                continue
            lo = w.degree(c[i]) if c[i] >= w.extend((), i, 0) else 0
            for k in (lo, lo + 1):
                if k > lim:
                    continue
                h = cols[i] + (w.extend((), i, k),) + ((),) * (j - i - 1)
                if h[::-1] < c[::-1]:
                    continue
                z = db._trial(edges, p, k)
                if not z or z.rows[0][0] > (lim,):
                    break
                if h == c:
                    match = (p, k)
                    if j + 1 < len(cols):
                        continue
                if best is None or z.rows < best.rows:
                    best = z
                break
        if match is None:
            break
        edges += (match,)
    if best is None:
        raise ArithmeticError("未找到本档 Y 上界")
    return lt.LiftedTree(d, best.rows, a)


def priced(y, p, d, a, W, live):
    prev = lt.prefee(d, a, 0, y)
    if a and W == (a + 1,) and not live:
        prev = prev[:1]
    h = tuple((i, ()) for i in W)
    if not live and W[-1]:
        h = h[:-1] + ((W[-1] - 1, (((y, gr.BARE),),)),)
    return tuple((p, g) for g in prev + h)


def _parse_pieces(d, a, parts):
    def decode(i):
        return tuple((word, decode(c)) for c, word in children[i])

    children = [[] for _ in range(len(parts) + 1)]
    for i, (p, word) in enumerate(parts, 1):
        if not 0 <= p < i:
            raise ValueError
        children[p].append((i, word))
    return lt.LiftedTree(d, decode(0), a)


def upper_b(d, a, t):
    lim = (a or d) + 1
    code = gr.encode(t, check=False)
    _, rows = code[1][0][1]
    best = None
    parents = [()]
    prefix = []
    for i in range(1, len(rows) + 1):
        c = rows[i] if i < len(rows) else ()
        x = i + 2
        start = c[0][0] if c else 2
        for p in range(max(start, 2), x):
            v = parents[p - 2]
            words = {v + (0,), (lim,)}
            if c and c[0][0] == p:
                u = ()
                k0 = 1 + int(bool(a))
                for j in range(k0, max(k0, len(c)) + 1):
                    hi = u[-1] if u else lim
                    degrees = {0, hi}
                    if j < len(c):
                        deg = c[j][1][0]
                        degrees.update((deg, deg + 1, deg + 2))
                    for k in degrees:
                        if k > hi:
                            continue
                        words.add(u + (k,))
                        words.add(u + (k, 0))
                    if j >= len(c):
                        break
                    q, (k, h) = c[j]
                    if q != p or h:
                        break
                    u += (k,)
            for W in words:
                if W <= v or W > (lim,):
                    continue
                for live in (False, True):
                    if live and W == (lim,):
                        continue
                    col = priced(x, p, d, a, W, live)
                    if c and col < c:
                        continue
                    tail = (col,)
                    if live:
                        tail += (priced(x + 1, x, d, a, W + (0,), False),)
                    temp = ((), ((0, (d, rows[:i] + tail)),))
                    if temp < code or best and temp >= best[0]:
                        continue
                    try:
                        parts = (
                            prefix + [(p - 2, W)] + ([(i, W + (0,))] if live else [])
                        )
                        z = _parse_pieces(d, a, parts)
                        if z.compact() != temp:
                            continue
                    except ValueError:
                        continue
                    best = temp, z
        if not c:
            break
        k0 = 1 + int(bool(a) and len(c) > 2)
        h = tuple(k + int(bool(F)) for p, (k, F) in c[k0:])
        if not h or not 2 <= c[0][0] < x:
            break
        if c not in (
            priced(x, c[0][0], d, a, h, False),
            priced(x, c[0][0], d, a, h, True),
        ):
            break
        parents.append(h)
        prefix.append((c[0][0] - 2, h))
    if best is None:
        raise ArithmeticError("未找到本档 BT 上界")
    return best[1]


def bounds(t, bside=False, d=0, a=0, *, check=True):
    t = tuple(t)
    if check and not (bt_standard(t) if bside else w.standard(t)):
        raise ValueError("要求标准项")
    small = lt.LiftedTree(d, (((0,), ()),), a)
    end = ceiling(d, a)
    if t < small.at(bside):
        return Interval(t, bside, None, direct(small))
    if t >= end.at(bside):
        return Interval(t, bside, end, end if t == end.at(bside) else None)
    z = (upper_b if bside else upper_y)(d, a, t)
    top = direct(z)
    if t == top.at(bside):
        return Interval(t, bside, top, top)
    edges = db._edges(z.source)
    p, k = edges[-1]
    if k:
        raise ArithmeticError("上界应在零末处")
    if not p:
        lower = direct(lt.LiftedTree(d, db._tree(edges[:-1]).rows, a))
    else:
        lower = pole(d, a, z.rows)
    if not lower.at(bside) <= t < top.at(bside):
        raise ArithmeticError("邻界反序")
    return Interval(t, bside, lower, lower if t == lower.at(bside) else top)


def locate(t, bside, d, *, check=True):
    t = tuple(t)
    if check and not (bt_standard(t) if bside else w.standard(t)):
        raise ValueError("要求标准项")
    i = -1
    j = d + 1
    while i + 1 < j:
        m = (i + j) // 2
        if lt.LiftedTree(d, (((0,), ()),), m).at(bside) <= t:
            i = m
        else:
            j = m
    out = bounds(t, bside, d, max(i, 0), check=False)
    if out.above is None and i < d:
        return Interval(
            t, bside, out.below, direct(lt.LiftedTree(d, (((0,), ()),), i + 1))
        )
    return out


def locate_all(t, bside=False, *, check=True):
    """在全部第二层直接树及其缺口下端求界。"""
    t = tuple(t)
    if check and not (bt_standard(t) if bside else w.standard(t)):
        raise ValueError("要求标准项")
    if bside:
        d = gr.encode(t, check=False)[1][0][1][0] if len(t) > 1 and t[1] else 0
    else:
        d = max(0, t[1] - 3) if len(t) > 1 else 0
    box = locate(t, bside, d, check=False)
    low = box.below
    high = box.above
    if low is None and d:
        low = ceiling(d - 1, d - 1)
    if high is None:
        high = direct(lt.LiftedTree(d + 1, (((0,), ()),), 0))
    return Interval(t, bside, low, high)


def translate(t, bside=False, *, check=True):
    t = tuple(t)
    if bside:
        if len(t) != 2 or t[0] or len(t[1]) != 1:
            raise ValueError("需要一根一槽")
        d = gr.encode(t, check=False)[1][0][1][0]
    else:
        if len(t) < 10 or type(t[1]) is not int or t[1] < 3:
            raise ValueError("需要至少十位")
        d = t[1] - 3
    return locate(t, bside, d, check=check).convert()
