"""普通末列的有限条件。只处理末列在投影外层可见且没有高事件的情况。

检查足以验证该点的共尾归纳步，不代替对所有更低端点的归纳假设。
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from full import weak_y as wy
from low.native_bt import bt_step
from low.static_norm import rise

from . import frame
from . import open_price as op
from .alias_check import Unsupported, ensure
from .canonical_scope import fields
from .ladder import Y_TOP, Projection


class Inspect(Projection):
    """记录计算某个主列的价格时所需的其他主列。"""

    def __init__(self, y):
        super().__init__(y, check=False)
        self.dependencies = set()
        self.stack = []
        self.methods = {}

    def rate(self, i):
        if self.stack:
            self.dependencies.add((self.stack[-1], i))
        self.stack.append(i)
        t = super().rate(i)
        self.stack.pop()
        return t

    def price(self, i, r):
        if self.active(i, r):
            q = self.names[i][r]
            owner = self.cover[i][q]
            if (
                r + 1 == len(self.parents[i])
                and self.mark[i] < 0
                and i + 1 in self.main
                and self.mark[i + 1] == q
            ):
                owner = i + 1
            ensure(owner not in self.busy, "内表行价有自调用")
        return super().price(i, r)

    def column(self, i, skip=0):
        self.methods[i] = skip
        q = self.mark[i]
        if q >= 0:
            ensure(self.cover[i][q] not in self.busy, "内表高行有自调用")
        return super().column(i, skip)


def edge(c):
    w = ()
    data = {}
    for p, exp in c:
        w = rise(w, exp)
        data[p] = w
    return data


def direct_le(left, right):
    if len(left) > len(right):
        return False
    for c, d in zip(op.encode(left), op.encode(right)):
        target = edge(d)
        if any(h > target.get(p, ()) for p, h in edge(c).items()):
            return False
    return True


@dataclass(frozen=True)
class Result:
    word: tuple
    raw: tuple
    term: tuple
    source_period: int
    target_period: int
    first_tile: int
    terminal_tiles: tuple
    fold_count: int


def tile_data(P, x, w):
    """初段为第 0 块，其后编号为 1,…,7。"""

    def tile(t):
        return 0 if t < x else 1 + (t - x) // w

    m = P.vis
    counts = Counter(tile(t) for t in m)
    ensure(set(P.rates) == P.main, "有未经检查的主列")
    for i, (h, full, end) in frame.records(P).items():
        ensure(tile(end - 1) == tile(i), "主列的私段越过块尾")
        ensure(all(p >= P.N or p <= P.mark[i] for p in fields(h)), "开放名越过所属父")
    for i, j in P.dependencies:
        if tile(i) == tile(j) or tile(j) == 0:
            continue
        h, full, end = P.rates[j]
        ensure(
            j == x + tile(i) * w
            and j in P.main
            and full
            and end == j + 1
            and not any(start == j for start, _ in P.dependencies),
            "私段跨块调用另一主列",
        )
    for i in range(x, P.N, w):
        prev = i - 1
        linked = (
            P.mark[i] >= 0
            and P.mark[prev] == P.mark[i]
            and P.parents[i] == (prev,) * (len(P.parents[prev]) + 1)
        )
        ensure(not linked, "跨缝连线")
    for t in range(x, P.N):
        k = tile(t)
        for q in P.names[t]:
            owner = P.cover[t].get(q)
            if owner is not None:
                ensure(tile(owner) in {0, k}, "取价点在另一复制块内")
    return tuple(counts[t] for t in range(8))


def check(y, *, native=True, chain=()):
    y = tuple(y)
    ensure(y < Y_TOP and y and y[-1] > 1 and wy.standard(y), "需要本段内标准极限项")
    P = frame.scene(Inspect, y, chain)
    x = len(y) - 1
    ensure(P.mark[x] < 0 and P.parents[x], "有标记的末列")
    a = P.parents[x][-1]
    w = x - a
    U = P.before
    m = P.vis
    ensure(x in m and a in m and U[-1][-1] == (m[a], ()), "末端不在外层")
    frame.location(P, a)
    width = m[x] - m[a]
    anchor = m[a]
    S = frame.normal(P, native)
    ensure(S[-1] and not S[-1][-1][1], "水平投影未保留裸尾")
    y7 = wy.step(y, 7, check=False)
    probe = frame.scene(Inspect, y7, chain)
    V = probe.before
    counts = tile_data(probe, x, w)
    ensure(counts[0] in (anchor, anchor + width), "首块长度")
    ensure(counts[1:5] == (width,) * 4, "中间块长度")
    offset = counts[0] + 2 * width
    # 其后所有移动的父号应在前一块或更晚的块中。
    ensure(
        all(p < anchor or p >= offset - width for p in fields(V[offset:])),
        "中间段仍使用早先块内的活动位置",
    )
    # 确认第 3 和第 4 块按同一规则改号。
    from .activate import translate

    ensure(
        V[offset + width : offset + 2 * width]
        == translate(V[offset : offset + width], anchor, width),
        "中间块的位置",
    )
    lower = bt_step(U, 3)
    upper = bt_step(U, 7)
    ensure(V[: len(lower)] == lower and len(lower) >= offset + width, "缺少下界前缀")
    ensure(direct_le(V, upper), "缺少逐父上界")
    ensure(frame.valid(probe), "实际第七支不合格")
    return Result(y, U, S, w, width, counts[0], counts[5:], len(probe.rates))


if __name__ == "__main__":
    import sys

    from low import parse_y, show_bt

    for src in sys.argv[1:]:
        try:
            z = check(parse_y(src))
        except Unsupported as err:
            print("未覆盖", src, str(err))
        else:
            print("局部条件通过", src, "→", show_bt(z.term))
            print("周期", z.source_period, z.target_period, "末三块", z.terminal_tiles)
