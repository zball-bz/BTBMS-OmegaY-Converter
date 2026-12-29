"""可重复的自名完整段。相对算法与依赖见 chain_splice.md。"""

from __future__ import annotations

from functools import lru_cache

from full import normal_y as ny
from full import ordinal_y as oy
from full import static_y as sy
from full import theta_y as ty
from full import weak_y as wy
from full.embedding import bt_standard
from low import bridge, plain_y
from low.native_bt import bt_step, show_bt

from . import cnf_upper as cnf
from .chain_chi import ChiConverter, RelativeChi, limits
from .chain_lift import Outside, Point, _unplant
from .chain_width import masses

MARK = (4, 9, 14, 17, 7)


def append(b):
    p = len(b)
    return b + (
        ((0, ()), (0, ())),
        ((p, (((p + 1, ()), (p, ())),)),),
        ((p, ()), (p, ())),
    )


@lru_cache(maxsize=512)
def cap(levels):
    p = Point.at(levels)
    b, y = limits(p)
    m = len(p.b)
    top = b + (((m, ()), (0, ())), ((m + 3, ()),) * 4)
    if not bt_standard(top):
        raise Outside("自名组上界未通过标准性")
    return top, ny.normalize(y + (6, 10, 18))


def material(b, k):
    p = len(b)
    out = append(b)
    for _ in range(k):
        out += (((p, ()), (0, ())), ((len(out), ()),) * 4)
    return out


def mark(k):
    return MARK + (6, 10, 18) * k


@lru_cache(maxsize=512)
def extended_cap(levels):
    p = Point.at(levels)
    top = material(p.b, 1) + (((len(p.b) + 3, ()),),)
    if not bt_standard(top):
        raise Outside("最后的第一行付款未通过标准性")
    return top, ny.normalize(ty.strong(p.y) + mark(1) + (7,))


def pieces(p, b, read, k=0):
    raw = ty.strong(p.y)
    reg = {0: (2, 1)}
    pos = {0: 1}
    groups = set()
    check = {}
    i = len(p.b)
    while i < len(b):
        c = b[i]
        if not c or c[0][1]:
            raise Outside(("首槽不是裸父", i))
        q = c[0][0]
        if not q:
            nxt = material(b[:i], k)
            if b[: len(nxt)] != nxt:
                if b >= nxt:
                    raise Outside("越过自名整组")
                break
            reg = {0: (2, 1), i: (4, 2, 1)}
            pos[i] = len(raw)
            groups.add(i)
            raw += mark(k)
            i = len(nxt)
            continue
        if q not in reg:
            raise Outside(("首父已退栈", q))
        reg = {j: t for j, t in reg.items() if j <= q}
        if len(c) == 1:
            v, j = _unplant(b, q, i)
            if not v:
                raise Outside("子树为空")
            raw += tuple(x + reg[q][0] for x in oy.thin(read(v)))
            del reg[q]
            i = j
            continue
        if len(c) > 3 or any(j in groups for j, _ in c[1:]):
            raise Outside(("高行触及受保护的组头", i))
        reg[i] = masses(c, reg)
        pos[i] = len(raw)
        check[len(raw)] = tuple(pos[j] for j, _ in c)
        raw += (reg[i][0],)
        i += 1
    if check:
        rows = wy.rows(raw, check=False)
        for pos0, parents in check.items():
            if tuple(q for h, q in rows[pos0]) != parents or any(
                wy.degree(h) for h, q in rows[pos0]
            ):
                raise ArithmeticError("外表的行父或行高不符")
    word = ny.normalize(raw)
    if not sy.fixed(word):
        raise ArithmeticError("不是共同不动点")
    return Point(p.levels, word, b[:i])


class Splice:
    def __init__(self, lower_y=None, lower_b=None):
        self.lower_y = lower_y
        self.lower_b = lower_b
        self.before = ChiConverter(lower_y, lower_b)
        self._to = lru_cache(maxsize=8192)(self._to)
        self._from = lru_cache(maxsize=8192)(self._from)
        self._local = lru_cache(maxsize=256)(self._local)

    def _local(self, p):
        return RelativeChi(p, self._to, self._from)

    def _from(self, b):
        if b < cnf.left((1, 0)):
            return self.before.from_BT(b, check=False)
        p = Point.at(cnf.bt_height(b, check=False))
        if b <= append(p.b):
            return self.before.from_BT(b, check=False)
        t, y = extended_cap(p.levels)
        if b > t:
            if self.lower_b:
                return self.lower_b(b)
            raise Outside("BT 参数尚无算法 " + show_bt(b))
        if b == t:
            return y
        k = 1
        while material(p.b, k) < b:
            k += 1
        while k:
            if b == material(p.b, k):
                return ny.normalize(ty.strong(p.y) + mark(k))
            k -= 1
            q = pieces(p, b, self._from, k)
            if q.b == b:
                return q.y
            p = q
            if not bt_standard(material(p.b, k)):
                raise Outside("较低组上界未通过标准性")
        return self._local(p).to(b)

    def _to(self, y):
        if y < (1, 3, 9):
            return self.before.to_BT(y, check=False)
        p = Point.at(cnf.height(y))
        if y <= self.before.zone(p.levels).end:
            return self.before.to_BT(y, check=False)
        raw = ty.strong(p.y) + MARK
        t0 = append(p.b) + (((len(p.b), ()),),)
        y0 = ny.normalize(raw + (5,))
        if y == y0:
            return t0
        if y < y0:
            j = 0
            prev = p
            while True:
                b = bt_step(t0, j)
                w = ny.normalize(raw)
                if w == y:
                    return b
                if w > y:
                    return self._local(prev).reverse(y)
                prev = Point(p.levels, w, b)
                raw += MARK
                j += 1
        t, v = extended_cap(p.levels)
        if y > v:
            if self.lower_y:
                return self.lower_y(y)
            raise Outside("Y 参数尚无算法 " + plain_y.show_y(y))
        if y == v:
            return t
        k = 1
        while True:
            w = ny.normalize(ty.strong(p.y) + mark(k))
            if w == y:
                return material(p.b, k)
            if w > y:
                return bridge._locate(material(p.b, k), y, bt_step, self._from)
            k += 1

    def from_BT(self, b, *, check=True):
        if check and not bt_standard(b):
            raise ValueError("需要标准 BT")
        return self._from(b)

    def to_BT(self, y, *, check=True):
        if check and not wy.standard(y):
            raise ValueError("需要标准 Y 词")
        return self._to(tuple(y))


def test():
    c = Splice()
    for seq in ((1, 0), (1, 1), (2,), (2, 1, 0), (3, 2, 0, 0)):
        p = Point.at(seq)
        b, y = cap(seq)
        print(plain_y.show_y(y), "↔", show_bt(b))
        assert c.to_BT(y) == b and c.from_BT(b) == y
        for j in range(5):
            t = bt_step(b, j)
            v = c.from_BT(t)
            assert c.to_BT(v) == t
            if j:
                w = limits(p)[1] + (6, 10, 18)
                assert ny.normalize(wy.step(w, j - 1, check=False)) == v
        B, Y = extended_cap(seq)
        assert c.to_BT(Y) == B and c.from_BT(B) == Y
        for j in range(5):
            w = bt_step(B, j)
            v = c.from_BT(w)
            assert w == material(p.b, j + 1)
            assert ny.normalize(ty.strong(p.y) + mark(j + 1)) == v
            assert c.to_BT(v) == w
        for j in range(1, 4):
            t = bt_step(append(p.b) + (((len(p.b), ()),),), j)
            v = c.from_BT(t)
            assert c.to_BT(v) == t
            assert v == ny.normalize(ty.strong(p.y) + MARK * (j + 1))


if __name__ == "__main__":
    test()
