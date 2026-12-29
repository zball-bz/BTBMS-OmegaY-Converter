"""最后一笔若以单宿主结束，用一族真支前缀检验精确的逐份对应。"""

from dataclasses import dataclass
from functools import lru_cache
from math import inf

from full import weak_y as wy
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step

from . import j_multiple_prices as fees
from .j_named_child import _role
from .j_prices import _decode
from .j_unary import _at
from .reverse_open import _need


def truncate(t, n):
    _need(type(n) is int and n >= 1, "截短式只取正份")
    g = bt_step(t, n)
    p, h = g[-1][0]
    c = h[-1]
    return g[:-1] + (((p, h[:-1] + (c[:-1] + ((c[-1][0], ()),),)),),)


class _Capture(fees._Writer):
    def _higher(self, i, cost, first, last):
        if not last:
            return super()._higher(i, cost, first, last)
        self.actor = i
        self.start = first
        self.waiting = cost
        return self


@dataclass(frozen=True)
class Entry:
    t: tuple
    raw: tuple
    offset: int
    degree: int
    anchor: int
    payer: int
    final: int

    def word(self, n):
        """真实支只调整最后一个实事件的支付处。"""
        _need(type(n) is int and n >= 1, "只比较正份")
        hi = wy.step(self.raw, n, check=False)
        if self.payer == self.final:
            return hi
        width = len(self.raw) - 1 - self.anchor
        pos = self.final + n * width
        A, P = wy._unpack(hi, False)
        cut = _at(self.anchor + (n - 1) * width, self.degree - 1)
        _need(A[-1][pos] == _at(self.anchor + n * width), "末事件未达相应位置")
        tail = tuple(min(h, P[i].floor(cut)) for i, h in enumerate(A[-1]) if i > pos)
        return wy.decode(A[:-1] + (A[-1][: pos + 1] + tail,))

    def compare(self, n):
        _need(type(n) is int and n >= 1, "只比较正份")
        k = n + self.offset
        g = truncate(self.t, k)
        hi = normalize(wy.step(self.raw, n, check=False))
        lo = normalize(wy.step(self.raw, n - 1, check=False))
        z = normalize(self.word(n))
        _need(
            lo < z <= hi and ((z == hi) == (self.payer == self.final)), "未通过两端比较"
        )
        _need(
            bt_step(self.t, k - 1) < g < bt_step(self.t, k) and bt_standard(g),
            "截短式不合格",
        )
        _need(fees.invert(g) == z, "截短式与原生步不同")
        return g, z


@lru_cache(maxsize=4096)
def certify(t):
    _need(bt_standard(t), "须给真标准表")
    _, fields, _ = fees._structure(t)
    idx, key = fields[-1]
    _need(
        key and key[0] >= 2 and key[1] == -1, "末费需要至少一次双宿主，随后一次单宿主"
    )
    d = key[0]
    u = fees.raw(t)
    _need(normalize(u) == fees.invert(t), "上端复写不一致")
    _, _, a = wy.cut(u, check=False)
    W = wy.rows(u, check=False)
    _need(
        0 < a < len(W) - 2
        and all(j == a for _, j in W[-1])
        and W[-1][-1][0] == _at(a, d),
        "上端不满足直付条件",
    )
    _need(
        W[-2][-1][0] == _at(a) and _role(W[:-1], len(W) - 2, a) >= d,
        "末混合列没有直接收至锚，或锚不够高",
    )
    j = W[-2][-1][1]
    for k in (1, 2, 3):
        b = bt_step(t, k)
        try:
            state = fees._run(b, _Capture)
            if (
                not isinstance(state, _Capture)
                or state.actor != idx
                or state.waiting != (d - 1, inf)
            ):
                continue
            if state.live[idx] != j or max(state.history[idx]) != j:
                continue
            v = next((r for r in state.history[idx] if a <= r <= j), j)
            if wy.encode(u[:-1], check=False)[-1][v] != _at(a):
                continue
            state._higher(idx, state.waiting, state.start, False)
            m = len(u) - 1
            new = j + (m - a)
            if (
                state.live[idx] != new
                or state.bases[idx] > m
                or (new > m and state.masks[idx].get(m, (-1, -1)) < (d - 1, inf))
            ):
                continue
            first = next((z for z in state.history[idx] if m <= z <= new), new)
            if first != v + (m - a) or state.lower.get(len(state.frames), False):
                continue
            state._take(idx, state.waiting, False)
            if _decode(state.W) != wy.step(u, 1, check=False) or state.W[-1][-1] != (
                _at(m),
                new,
            ):
                continue
            if (
                max(state.history[idx]) != new
                or _role(state.W, len(state.W) - 1, m) < d
            ):
                continue
            entry = Entry(t, u, k, d, a, j, v)
            entry.compare(1)
            return entry
        except (ValueError, IndexError, KeyError, ArithmeticError):
            continue
    raise ValueError("未取得完整入口")
