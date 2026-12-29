"""需要二次探测时，真支由两个不同的整块平移给出。见 j_high_split.md。"""

from dataclasses import dataclass
from functools import lru_cache

from full import weak_y as wy
from full.normal_y import normalize

from . import j_high_returned as high
from . import j_high_witness as simple
from . import j_nested_names as nested
from . import j_unary as unary
from .chain_probe import _direct
from .j_prices import _decode
from .reverse_open import _need


def _probe(t):
    state, d = high._prepare(t)
    prior, mark, low = state.previous
    u, first, offset, p = high._activate(state, d)
    high._restore(state, u, (prior, wy.moved(mark, first, offset), low), p, 0, False)
    i = state.actor
    a = high._anchor(state, d - 1)
    W = state.W.copy()
    nested._lift(W, unary._at(a))
    _direct(W, a, unary._at(a, d))
    trial = _decode(W)
    lower = (
        high.names._Stack._end(state, i, float("inf"), False)
        if d == 2
        else high._activate(state, d - 1)[0]
    )
    return a, trial, lower


def _lift(u, seed, a):
    """把整个上端在 a 以后的列搬到试降的缝以后，包含实际探测时没有的末三位。"""
    m = len(seed) - 1
    A = wy.encode(u, check=False)
    B, P = wy._unpack(seed, False)
    B = list(B)
    P.append(wy._profile(P, B[-1], seed[-1]))
    vals = list(seed)
    for old in A[a + 1 :]:
        c = wy._copy(P, B, old, a, m - a)
        z = wy._save(P, c, True)
        B.append(c)
        P.append(wy._profile(P, c, z))
        vals.append(z)
    return tuple(vals)


def _inside(y, p):
    return all(c[p] for c in wy.encode(y, check=False)[p + 1 :])


def _transfer(e, z):
    p = e.p
    b = wy.rows(e.raw, check=False)[p][0][1]
    _need(
        z[:p] == e.raw[:p] and e.raw[b] < z[p] <= e.raw[p] and _inside(z, p),
        "平移的锚或底子树不合条件",
    )


def _cut(e, s, j, need, anchor=0):
    z = s[:j] + (s[j] + 1,)
    A, _, a = wy.cut(z, check=False)
    _need(
        a >= anchor
        and (a >= e.p or (a < e.p - 1 and wy.peak(A[-1]) > wy.extend((), 0, 0))),
        "这一次付款根在移位后不稳定",
    )
    w = wy.step(z, 2, check=False)[: j + 2]
    _need(len(w) == j + 2 and w[j] == s[j] and w[j + 1] >= need, "缝后读数不足")
    for word in (z, w):
        _transfer(e, word)
        if anchor:
            _need(_inside(word, anchor), "移位后的下降路径会越过探测缝")


@dataclass(frozen=True)
class Witness:
    entry: high.Entry
    left: simple.Witness
    right: simple.Witness
    z: int
    probe_result: tuple

    def join(self, tail, n):
        _need(type(n) is int and n >= 0, "份数须为非负整数")
        cut = len(self.left.lower)
        return self.left.move(self.left.lower, n) + self.right.move(tail, n)[cut:]

    def word(self, n):
        _need(type(n) is int and n > 0, "只处理正份")
        return self.join(self.right.lower, n)

    def compare(self, n):
        q, b, lo, w, hi = self.entry.compare(n)
        z = self.word(n)
        _need(self.entry.actual(n) == z, "逐笔真支与两段算式不一致")
        left = self.left.move(self.left.lower, n)
        r = wy.step(left[:-1] + (left[-1] + 1,), 2, check=False)
        _need(r[: len(left)] == left and r[len(left)] >= self.z, "第一步的前段不符")
        probe = wy.step(left + (self.z,), 1, check=False)
        _need(probe == self.join(self.probe_result, n), "两次复制的交换律没有通过")
        _need(probe[:-1] == z[:-4] and probe[-1] > z[-4], "探测末点不够高")
        for j in range(len(z) - 4, len(z) - 1):
            r = wy.step(z[:j] + (z[j] + 1,), 2, check=False)
            _need(
                r[j] == z[j] and r[j + 1] >= z[j + 1] + int(j + 2 < len(z)),
                "缝后第三段不够高",
            )
        u = normalize(z)
        _need(lo < w < u < hi, "真支未留在截短式和上界之间")
        return q, b, w, u, hi


@lru_cache(maxsize=512)
def certify(t):
    e = high.certify(t)
    a, trial, v = _probe(t)
    T, z = trial[:-1], trial[-1]
    u, p = e.raw, e.p
    m = len(T)
    _need(
        0 < a < p < m and m == len(u) - 3 and T[:-1] == u[:-4],
        "需要在实锚之前另有一个探测根",
    )
    _need(u[-4] - e.reduction <= T[-1] < u[-4], "保留段短于截短式或达到上端")
    _transfer(e, T)
    _cut(e, T, m - 1, z)
    _need(all(q >= z for q in T[a + 1 :] + u[p:-1]), "探测点在插入区留有额外祖先")
    A, _, r = wy.cut(trial, check=False)
    _need(r == a and not any(A[-1][a + 1 :]), "不是向早根的一次直接付款")
    Q = wy.step(trial, 1, check=False)
    G = _lift(u, Q[: m + 1], a)
    p1 = p + m - a
    B, seam, r = wy.cut(G, check=False)
    L = wy.extend((), 0, 0)
    _need(
        r == p1
        and seam[:p1] == B[p1]
        and seam[p1] == L
        and max(seam[p1:]) == L
        and G[-1] - 1 > G[p1],
        "搬入后的上端没有相应的最低行接缝",
    )
    _need(
        _inside(G[:-1], p1) and all(_inside(d, m) for d in (G, Q, v)),
        "搬入的区间没有保持底子树",
    )
    k = len(G) - 4
    _need(
        len(v) == len(G)
        and len(Q) == k + 1
        and v[:k] == Q[:-1] == G[:k]
        and v[k] < Q[-1] <= G[k],
        "高列、探测结果和结尾不相容",
    )
    upper = high.Entry(t, G, p1, 0)
    _transfer(upper, Q)
    _transfer(upper, v)
    for j in range(k, k + 3):
        _cut(upper, v, j, v[j + 1] + int(j < k + 2), m)
    return Witness(e, simple.Witness(e, T), simple.Witness(upper, v), z, Q)
