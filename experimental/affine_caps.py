"""BTBMS 无限紧凑词的精确比较，以及局部同端规则。

只在已经有标准下方共尾族的前提下，maximum 的结果保证标准。
若缺少这个前提，maximum 仅求具有同一无限紧凑词的最大合法式。
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass

from low.native_bt import _key, _word, bt_step, parse_bt, show_bt
from low.static_norm import rise


def _response(stack, j, W):
    w = ()
    for p, h in stack[j]:
        w = rise(w, _key(h, j))
        if w > W:
            return p
    return -1


def legal(T):
    """按实际键逐项检查 V、I、H、A 和所有者回返条件 S。"""

    def check(f, prefix, owners):
        stack = list(prefix)
        for c in f:
            j = len(stack)
            if prefix and (not c or c[0][0] < len(prefix) - 1):
                return False
            if any(a < b for a, b in itertools.pairwise(c)):
                return False
            stack.append(c)
            u = j - 1
            W = ()
            for p, h in c:
                if not 0 <= p < j:
                    return False
                key = _key(h, j)
                if p in owners and key >= owners[p]:
                    return False
                while u > p:
                    u = _response(stack, u, W)
                if u != p:
                    return False
                if h and not check(h, stack, {**owners, j: key}):
                    return False
                W = rise(W, key)
        return True

    return check(T, (), {})


@dataclass(frozen=True)
class InfiniteWord:
    prefix: tuple
    block: tuple
    increment: tuple

    def at(self, k):
        if k < 0:
            raise IndexError(k)
        if k < len(self.prefix):
            return self.prefix[k]
        n, j = divmod(k - len(self.prefix), len(self.block))
        return tuple(
            a + n * b for a, b in zip(self.block[j], self.increment[j], strict=True)
        )

    def compare(self, other):
        end = max(len(self.prefix), len(other.prefix)) + 2 * (
            len(self.block) + len(other.block)
        )
        for k in range(end):
            a = self.at(k)
            b = other.at(k)
            if a != b:
                return 1 if a > b else -1
        return 0


def infinite_word(T, *, check=True):
    if not T or not T[-1]:
        raise ValueError("需要非空的极限形状")
    if check and not legal(T):
        raise ValueError("未通过 BT 有限合法性检查")
    w0, w1, w2 = (tuple(_word(bt_step(T, j))) for j in range(3))
    b = w1[len(w0) :]
    c = w2[len(w1) :]
    if not b or w1[: len(w0)] != w0 or w2[: len(w1)] != w1 or len(b) != len(c):
        raise ValueError("原生词没有预期的前缀结构")
    delta = tuple(
        tuple(v - u for u, v in zip(a, d, strict=True))
        for a, d in zip(b, c, strict=True)
    )
    return InfiniteWord(w0, b, delta)


def _upward(T, start):
    """遍历各层的升帽，只生成在该位置严格提高的末裸。"""
    for j, col in enumerate(T):
        t = start + j
        for k in range(len(col) + 1):
            stop = col[k - 1][0] + 1 if k else t
            first = col[k][0] + 1 if k < len(col) else 0
            if start and not k:
                first = max(first, start - 1)
            for p in range(first, stop):
                yield T[:j] + (col[:k] + ((p, ()),),)
            if k < len(col):
                p, h = col[k]
                for a in _upward(h, t + 1):
                    yield T[:j] + (col[:k] + ((p, a),),)


def endpoints(T):
    """返回所有不小于 T 且无限紧凑词相同的合法端点。"""
    w = infinite_word(T)
    yield T
    for a in _upward(T, 0):
        if (
            a > T
            and legal(a)
            and bt_step(a, 1) < T
            and not w.compare(infinite_word(a, check=False))
        ):
            yield a


def maximum(T):
    return max(endpoints(T))


if __name__ == "__main__":
    import sys

    for arg in sys.argv[1:]:
        T = parse_bt(arg)
        print(show_bt(T), "→", show_bt(maximum(T)))
