"""闭高度 BTBMS → 同秩的原始弱 ω-Y。原始词一般需要另作 ω-Y 标准化。

从 BTBMS-omegaY 根目录导入 experimental.reverse_closed。森林和父号格式
同 low.native_bt。构造不用反查，不调用 ω-Y → BTBMS 方向。
"""

from __future__ import annotations

from functools import lru_cache

from low import native_bt as bt
from low import plain_y as y
from low import static_norm as st

BOUND = bt.parse_bt("(0)(1^(2,1))")
ENDPOINT = (1, 3, 4, 2, 5, 8, 10)


def _strip(forest, base=0):
    """去宿主，把每一层的空根和父号都恢复为独立的局部表示。"""
    result = []
    for j, c in enumerate(forest, base):
        if base and c == ((base - 1, ()),):
            result.append(())
            continue
        if (base and not c) or any(not base <= p < j for p, _ in c):
            raise ValueError("输入含跨宿主引用或无效父号")
        result.append(tuple((p - base, _strip(h, j + 1)) for p, h in c))
    return tuple(result)


def _public(g):
    """加分点，按阈值逐列作分列，返回实际公共图和每行的幂指数。"""
    table = st.rows(g)
    cuts = {(), st.ONE}
    for c in table:
        for v in c:
            cuts.update(v[:i] for i in range(1, len(v) + 1))
    levels = sorted(cuts)
    index = {h: i for i, h in enumerate(levels)}

    graph = []
    i = 0
    while i < len(table):
        c = table[i]
        h = index[st.top(c)]
        # 从右向左读严格新纪录，填满尚未找到最近父的行。
        parents = []
        for p in reversed(range(i)):
            parents.extend([p] * (index[c[p]] - len(parents)))
            if len(parents) == h:
                break
        side = bool(
            h
            and levels[h][-1]
            and parents[0] == parents[-1]
            and len(graph[parents[0]][0]) == h - 1
        )
        graph.append((tuple(parents), side))
        # 旁列只允许底行入边。普通列至多额外提供一行。
        bound = 1 if side else h + 1
        if bound < len(levels):
            limit = levels[bound]
            end = st.end(table, i, limit)
            if end > i:
                table = st.split(table, i, limit, end)
        i += 1
    return table, tuple(graph), levels


@lru_cache(maxsize=512)
def _profile(g):
    table, graph, levels = _public(g)
    roots = y.row_roots(graph)
    result = []
    image = {}

    def attach(height):
        # 有限指数 n 用 n−1 个空根。无限指数直接编译。
        if all(not c for c in height):
            payload = (((), False),) * (len(height) - 1)
        else:
            payload = _profile(height)
        start = len(result)
        secondary = (start - 1,) + result[-1][0][1:]
        for c, tag in payload:
            if c:
                result.append((tuple(start + q for q in c), tag))
            else:
                result.append((secondary, True))

    for i, (parents, side) in enumerate(graph):
        image[i] = len(result)
        result.append((tuple(image[q] for q in parents), side))
        if not parents:
            continue
        h = len(parents)
        exponent = levels[h][-1]
        if side:
            attach(exponent)
        elif exponent:
            # 短穿越到本组末尾。独立补一枚供宽旁列，避免误删原有的下一枚。
            owner = roots[i][-1]
            source = st.child(table, i, owner)
            if i + 1 == len(graph) or not table[i + 1][source]:
                result.append(((image[owner],) * h, True))
                attach(exponent)
    return tuple(result)


def compile_profile(forest, *, check=True):
    """返回 low.plain_y 的父表。只对不超过 BOUND 的标准 BT 式作保证。"""
    if forest > BOUND:
        raise ValueError("超出闭高度初段")
    if forest == BOUND:
        return y.encode(ENDPOINT)
    if check and not bt.reachable(BOUND, forest):
        raise ValueError("输入不是标准 BT 式")
    return _profile(_strip(forest))


def compile_bt(forest, *, check=True):
    """直接构造同秩 ω-Y 词，返回数值元组。返回值未作 ω-Y 标准化。"""
    graph = compile_profile(forest, check=check)
    raw = y.decode(graph)
    if check and y.encode(raw) != graph:
        raise AssertionError("ω-Y 父表回读失败")
    return raw
