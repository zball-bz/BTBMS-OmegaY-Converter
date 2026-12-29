"""有限检查一个高标记付款能否化成重复的 BT 带名块，见 activated.md。"""

from __future__ import annotations

from dataclasses import dataclass

from full import weak_y as wy
from low.native_bt import bt_step

from . import dynamic_norm as dy
from . import frame
from . import open_price as op
from .activate import translate
from .alias_check import Unsupported, ensure
from .canonical_scope import fields
from .ladder import Y_TOP
from .ordinary_check import Inspect, direct_le, edge


def remap_local(c, x, names):
    def f(v):
        return names[v] if v < x else names[x] + v - x

    def key(h):
        return tuple(tuple((f(p), key(g)) for p, g in col) for col in h)

    return tuple((f(p), key(h)) for p, h in c)


def compare(A, B, mapping, base=0):
    """A 到 B 的严格递增位置映射。只需核对每个直接父的最末边界。"""
    ensure(len(A) == len(mapping) and mapping[-1] < len(B), "位置边界")
    ensure(all(x < y for x, y in zip(mapping, mapping[1:])), "不是递增映射")
    goals = frame.rows(B, base)
    for x, c in enumerate(A):
        r = mapping[x]
        q = remap_local(c, x, mapping)
        costs = edge(tuple((v, op.item(h, r)) for v, h in q))
        if any(goals[r][v] < cost for v, cost in costs.items()):
            return False
    return True


def slots(P, U, p, w, r):
    def tile(t):
        return -1 if t <= p else (t - p - 1) // w

    mp = P.vis
    ensure(p in mp and mp[p] == r, "原根未保留")
    ensure(set(P.rates) == P.main, "有未求价的主列")
    ensure(
        all(tile(i) == tile(e - 1) for i, (h, full, e) in frame.records(P).items()),
        "私段跨缝",
    )
    for i, (h, full, e) in frame.records(P).items():
        ensure(all(a >= P.N or a <= P.mark[i] for a in fields(h)), "外名越界")
    for i, j in P.dependencies:
        if tile(j) not in {-1, tile(i)}:
            ensure(
                tile(j) < tile(i)
                and P.mark[j] in {p + b * w for b in range(tile(i))}
                and P.rates[j][0] == P.K(P.mark[j]),
                "跨块借价",
            )
    k = len(P.parents[p])
    packet = P.names[p + w][k:]
    ensure(packet and packet[0] == p, "接缝中缺少本根")
    size = len(packet)
    for s in range(1, 6):
        a = p + s * w
        ensure(a in mp and P.mark[a] < 0, "接缝被删或带标")
        for i in range(a + 1, min(a + w + 1, P.N)):
            if a not in P.names[i]:
                continue
            final = k + s * size + 1
            added = P.names[i][k:final]
            expected = tuple(q + b * w for b in range(s) for q in packet) + (a,)
            ensure(added == expected, "插行顺序")
            ensure(len(set(P.parents[i][k:final])) == 1, "插行更换了父")
            for j in range(s):
                q = p + j * w
                ensure(
                    P.active(i, k + j * size) and P.price(i, k + j * size) == P.K(q),
                    "早行非饱和价格",
                )
    return mp


@dataclass(frozen=True)
class Result:
    word: tuple
    raw: tuple
    term: tuple
    site: int
    width: int
    target_width: int
    expanded_width: int
    factor: int


def check(y, *, native=True, chain=()):
    y = tuple(y)
    ensure(y < Y_TOP and y and y[-1] > 1 and wy.standard(y), "需要段内标准极限词")
    A = frame.scene(Inspect, y, chain)
    x = len(y) - 1
    p = A.mark[x]
    ensure(p >= 0 and p < A.parents[x][0], "不是向旧根支付的混合末标")
    U = A.before
    ap = A.vis
    ensure(p in ap and A.cover[x][p] in A.rates, "无外根或主列")
    frame.location(A, p)
    a = ap[p]
    w = x - p
    ensure(A.rate(A.cover[x][p])[1], "末价未饱和")
    ensure(U[-1] and U[-1][-1] == (a, ()), "末槽非相应裸付费")
    S = frame.normal(A, native)
    ensure(S[-1] and not S[-1][-1][1], "正规式非裸尾")
    v = wy.step(y, 5, check=False)
    P = frame.scene(Inspect, v, chain)
    R = P.before
    mp = slots(P, R, p, w, a)
    delta = mp[p + w] - a
    W = len(U) - 1 - a
    factor = 1 + delta - W
    ensure(factor >= 1, "块长过短")
    init = U[: a + 1]
    B = R[a + 1 : a + 1 + delta]
    ensure(init == R[: a + 1], "初段改变")
    for j in range(1, 5):
        l = a + j * delta
        ensure(mp[p + j * w] == l and mp[p + (j + 1) * w] == l + delta, "接缝未对齐")
        ensure(R[l + 1 : l + 1 + delta] == translate(B, a, j * delta), "中间块未固定")
    T = R[a + 1 + 5 * delta :]
    ensure(all(v < a or v >= a + 4 * delta for v in fields(T)), "尾段引用更早的活动块")
    ensure(len(T) < delta, "尾块过长")
    ensure(
        direct_le(R, R[: a + 1 + 5 * delta] + translate(B, a, 5 * delta)),
        "尾块未被完整块盖住",
    )
    B0 = init + B
    D0 = bt_step(U, 1)[: a + 1 + W]
    D1 = bt_step(U, factor)[: a + 1 + factor * W]
    ensure(len(D0) == a + 1 + W and len(D1) == a + 1 + factor * W, "原生块形错误")
    ensure(compare(D0, B0, tuple(range(a + W)) + (a + delta,), P.base), "下侧单块嵌入")
    indices = tuple(range(a + W)) + tuple(a + j * W for j in range(1, factor + 1))
    ensure(compare(B0, D1, indices, P.base), "上侧单块嵌入")
    for full in (D0, B0):
        q = frame.rows(full, P.base)
        ensure(q[-1][a] >= dy.top(q[a]), "末点未恢复原根全部旧联系")
    ensure(frame.valid(P), "实支查询不合格")
    return Result(y, U, S, a, w, W, delta, factor)


if __name__ == "__main__":
    import sys

    from low import parse_y, show_bt

    for arg in sys.argv[1:]:
        try:
            z = check(parse_y(arg))
            print(
                arg,
                "→",
                show_bt(z.term),
                "块长",
                z.width,
                z.target_width,
                z.expanded_width,
                "倍数",
                z.factor,
            )
        except Unsupported as e:
            print("未覆盖", arg, str(e))
