"""弱 ω-Y 初段至 (1,3,8,9) 的候选转换，见 cold_shared.md。

这里只覆盖高事件在非原根付款且这次付款发生在叶上的情形。
两端均核对原生标准性，验证不代替整段等秩定理。
"""

from __future__ import annotations

from functools import lru_cache

from full import embedding
from full import weak_y as wy
from full.fan import BudgetExceeded, Inconsistent
from low.native_bt import parse_bt

from . import query_price as qp
from .ladder import Projection

Y_TOP = (1, 3, 8, 9)
B_TOP = parse_bt("(0)(1^(2,1),1^(2))(2^(3,1),2^(3))(3)")


class SharedProjection(Projection):
    """把共享高叶降低到复合低行，再恢复两类收费。"""

    def __init__(self, word, *, check=True):
        word = tuple(word)
        if word >= Y_TOP:
            raise ValueError("读表只处理严格小于 1,3,8,9 的词")
        self.uplink = {}
        raised = {}
        shadow = list(word)
        for t, r in enumerate(wy.rows(word, check=check)):
            if not r or wy.degree(r[-1][0]) == 0:
                continue
            h, q = r[-1]
            s = wy.root(h)
            if s == q:
                continue
            if h != wy.extend((), s, 1) or s >= q:
                raise ValueError("超出初段的共享高事件")
            self.uplink[t] = q
            raised[q] = s
            shadow[t] -= 1
        super().__init__(tuple(shadow), check=False)
        self.shadow = self.y
        self.y = word
        for t, q in self.uplink.items():
            if (
                self.end[t] != t + 1
                or self.mark[t] != raised[q]
                or self.mark[q] != raised[q]
                or self.parents[t] != (q,) * (len(self.parents[q]) + 1)
                or (t > q + 1 and self.uplink.get(t - 1) != q)
            ):
                raise Inconsistent("共享高事件没有构成初始叶串")
        if any(q in self.uplink or self.width[q] != 2 for q in raised):
            raise Inconsistent("共享高叶的父列有更高嵌套")
        self.uplink.update(raised)

    def column(self, x, skip=0):
        c = super().column(x, skip)
        if x not in self.uplink:
            return c
        q = self.uplink[x]
        s = self.mark[x]
        n = self.width[x]
        if c[-n:] != ((s, ()),) * n:
            raise Inconsistent("共享叶所依赖的主列没有饱和")
        c = c[:-n]
        one = (((self.N, ()),),)
        while c and c[-1][0] == q and c[-1][1] < one:
            c = c[:-1]
        return c + ((q, one),)


@lru_cache(maxsize=2048)
def _compute(y, verify):
    if y == Y_TOP:
        return B_TOP
    return qp.normalize(SharedProjection(y, check=False).raw(), verify=verify)


def predict(y, *, check=True, verify=False):
    y = tuple(y)
    if y > Y_TOP or (check and not wy.standard(y)):
        raise ValueError("需要 1,3,8,9 及以下的标准弱 ω-Y 词")
    b = _compute(y, verify)
    if check and not embedding.bt_standard(b):
        raise Inconsistent("候选像未通过原生 BT 标准性检验")
    return b


def invert_digits(b, *, budget=None):
    """逐位取最大不超过目标的候选前缀，返回之前核验正向。"""
    if b > B_TOP or not embedding.bt_standard(b):
        raise ValueError("需要本段内的原生标准 BT 表")
    w = ()
    calls = 0
    while predict(w, check=False) != b:

        def below(n):
            nonlocal calls
            calls += 1
            if budget is not None and calls > budget:
                raise BudgetExceeded("达到反查预算，未作判定")
            z = w + (n,)
            return z <= Y_TOP and wy.standard(z) and predict(z, check=False) <= b

        a, c = 0, 1
        while below(c):
            a, c = c, c * 2
        while c > a + 1:
            m = (a + c) // 2
            if below(m):
                a = m
            else:
                c = m
        if a == 0:
            raise Inconsistent("在候选前缀树上未找到对应点")
        w += (a,)
    if predict(w) != b:
        raise Inconsistent("正向复核失败")
    return w


if __name__ == "__main__":
    import sys

    from low import parse_y, show_bt

    for src in sys.argv[1:]:
        if src.startswith("("):
            print(",".join(map(str, invert_digits(parse_bt(src)))))
        else:
            print(show_bt(predict(parse_y(src))))
