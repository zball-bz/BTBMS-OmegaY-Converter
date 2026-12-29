"""J_D = [x,x]^(D−1)[x] 的同高树和不同 D 的独立和。

给出两个子集间的保序双射。跨越这些子集之间的间隙是否保持秩仍待证明。
见 j_trees.md。内存中的 BT 父号从 0 开始，树的根深度也为 0。
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from itertools import groupby

from full import blocks
from full import weak_y as wy
from full.embedding import bt_standard
from full.fan import BudgetExceeded, Inconsistent


def require(ok, what):
    if not ok:
        raise ValueError(what)


@dataclass(frozen=True)
class Level:
    low: int
    high: int

    @property
    def width(self):
        return self.high - self.low + 1


def _positive(x):
    return type(x) is int and x > 0


def stages(D):
    """逐层产生 (深度, 叶数区间, 满列的 (实次数, 行前数值) 串)，从深度 2 开始。"""
    require(_positive(D), "次数 D 应为正整数")
    current = ((0, 2 * D + 5),) + tuple((k, D + 1 - k) for k in range(D))
    depth = 2
    while True:
        due = tuple((j, b) for k, b in current for j in range(k + 1))
        high = 1 + sum(b for _, b in due)
        low = 1 + due[0][1] + due[1][1]
        new = []
        price = high
        for j, b in due:
            new.append((j, price))
            price -= b
        current = tuple(new)
        yield depth, Level(low, high), current
        depth += 1


@lru_cache(maxsize=4096)
def block(D, depth):
    """输入深度至少为 2。前两个次数有闭式，通用递推见 stages。"""
    require(_positive(D) and _positive(depth) and depth >= 2, "要求 D≥1 且深度≥2")
    if D == 1:
        v = 4 + (depth + 1) * (depth + 2) // 2
        return Level(v, v)
    if D == 2:
        j = depth - 2
        return Level(6 + (3 * j + 7) * 2**j, 5 + (j + 3) * 2 ** (j + 2))
    for d, t, _ in stages(D):
        if d == depth:
            return t


def order(levels):
    """判先序深度及各兄弟子树是否弱降。空元组是单根。"""
    stack = [0]
    before = {}
    for i, d in enumerate(levels, 1):
        if not _positive(d) or d > len(stack):
            return False
        while d < len(stack):
            a = stack.pop()
            p = stack[-1]
            if p in before and levels[before[p] - 1 : a - 1] < levels[a - 1 : i - 1]:
                return False
            before[p] = a
        stack.append(i)
    while len(stack) > 1:
        a = stack.pop()
        p = stack[-1]
        if p in before and levels[before[p] - 1 : a - 1] < levels[a - 1 :]:
            return False
    return True


def price(D, x):
    """同一高度中的 D−1 列双宿主和最后一列单宿主。"""
    require(_positive(D), "次数 D 应为正")
    return (((x, ()), (x, ())),) * (D - 1) + (((x, ()),),)


def tree(D, levels, *, check=True):
    """从深度词恢复 BT 单根树。"""
    require(_positive(D), "次数 D 应为正")
    if check:
        require(order(levels), "不是同胞不增的深度词")
    stack = [0]
    output = [()]
    for x, d in enumerate(levels, 1):
        require(_positive(d) and d <= len(stack), "深度跨级")
        del stack[d:]
        output.append(((stack[-1], price(D, x)),))
        stack.append(x)
    return tuple(output)


def parse_tree(b):
    """读出单根树的 D 和先序深度词。单根孤点约定返回 D=1。"""
    require(b and not b[0], "需要单根树")
    if len(b) == 1:
        return 1, ()
    require(len(b[1]) == 1, "首个非根列应只有一笔")
    D = len(b[1][0][1])
    stack = [0]
    levels = []
    for x, c in enumerate(b[1:], 1):
        require(len(c) == 1 and c[0][1] == price(D, x), "全树须使用同一 J_D")
        p = c[0][0]
        while stack and stack[-1] != p:
            stack.pop()
        require(stack, "父号不在当前先序栈上")
        levels.append(len(stack))
        stack.append(x)
    result = tuple(levels)
    require(order(result), "同胞子树不是不增的")
    return D, result


def code(D, levels, *, check=True):
    """对子树按先序编码。check=False 还允许检查不合法的深度次序。"""
    require(_positive(D), "次数 D 应为正")
    if check:
        require(order(levels), "不是同胞不增的深度词")
    if max(levels, default=0) < 2:
        return (1,) + (D + 2,) * len(levels)
    groups = [(i, sum(1 for _ in g)) for i, g in groupby(levels)]
    t = [1, D + 2, D + 3, 2]
    for j, (i, n) in enumerate(groups):
        up = j + 1 < len(groups) and groups[j + 1][0] > i
        if i == 1:
            t.extend([D + 4] * n)
            if up:
                t.append(2 * D + 5)
        elif up:
            t.extend([block(D, i).high] * n)
        else:
            level = block(D, i)
            q, r = divmod(n, level.width)
            t.extend([level.high] * q)
            if r:
                t.append(level.low + r - 1)
    return tuple(t) + (D + 4,)


def parse_code(y, *, max_nodes=None):
    """通过短前缀和各层的不交整数区间反读。最后用规范编码核对。"""
    y = tuple(y)
    require(y and y[0] == 1 and all(_positive(v) for v in y), "需要单根 Y 树码")
    if len(y) == 1:
        return 1, ()
    D = y[1] - 2
    require(D >= 1, "不是 J_D 树码")
    if all(v == D + 2 for v in y[1:]):
        if max_nodes is not None and len(y) > max_nodes:
            raise BudgetExceeded("超过可展开的节点数")
        return D, (1,) * (len(y) - 1)
    require(
        y[:6] == (1, D + 2, D + 3, 2, D + 4, 2 * D + 5) and y[-1] == D + 4,
        "非平凡树的头尾不合",
    )
    levels = []
    i = 4
    while i < len(y) - 1:
        v = y[i]
        if v == D + 4:
            k = 1
            d = 1
            if y[i + 1] == 2 * D + 5:
                i += 1
        else:
            d = 2
            while block(D, d).high < v:
                d += 1
                require(d <= len(y), "不可能达到这个深度")
            t = block(D, d)
            require(v >= t.low, "数字落在两个层区间之间")
            k = 1 if v == t.high and y[i + 1] > v else v - t.low + 1
        if max_nodes is not None and len(levels) + k + 1 > max_nodes:
            raise BudgetExceeded("超过可展开的节点数")
        levels.extend([d] * k)
        i += 1
    r = tuple(levels)
    require(code(D, r) == y, "非规范树码")
    return D, r


def predict(y, *, max_nodes=None, check=True):
    """从纯树码或这些码的标准独立和复原 BT 森林。"""
    parts = blocks.split_y(y, check=check)

    def build():
        left = max_nodes
        for c in parts:
            d, r = parse_code(c, max_nodes=left)
            if left is not None:
                left -= len(r) + 1
                if left < 0:
                    raise BudgetExceeded("超过可展开的节点数")
            yield tree(d, r)

    b = blocks.pack_bt(build())
    if check and not bt_standard(b):
        raise Inconsistent("纯树的 BT 标准性检查失败")
    return b


def invert(b, *, check=True):
    """任意多个独立的同高树，每个分量可用自己的 D。"""
    parts = blocks.split_bt(b, check=check)
    y = blocks.pack_y(code(*parse_tree(t)) for t in parts)
    if check and not wy.standard(y):
        raise Inconsistent("纯树的 Y 标准性检查失败")
    return y


def bare(b, *, check=True):
    """在单根同高树末尾添一枚裸列的候选。检查两个原生标准域。"""
    b = tuple(b)
    require(len(b) > 1 and len(b[-1]) == 1 and not b[-1][0][1], "末列应只有一个裸父")
    if check:
        require(bt_standard(b), "非标准 BT 项")
    D, levels = parse_tree(b[:-1])
    y = code(D, levels)
    p = b[-1][0][0]
    require(0 <= p <= len(levels), "越界的裸父")
    if not p:
        z = y + (2,)
    elif max(levels) == 1:
        z = y + (D + 3,)
    else:
        d = levels[p - 1]
        v = D + 4 if d == 1 else block(D, d).high
        if d == 1 or p < len(levels):
            z = y[:-1] + (v + 1,)
        else:
            z = y[:-2] + (v, v + 1)
    if check and not wy.standard(z):
        raise Inconsistent("末裸原像没有通过原生标准性")
    return z
