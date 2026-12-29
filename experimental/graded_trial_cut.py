"""临时首截 β°：只在真实槽从严格低于 s₀ 处付到区间时才停止。

实际材料的换父满足实路 B，在那里另用完整版本检查二者相同。
"""

from . import graded_letters as g
from .graded_typed_cut import Cut as PaidCut


class Cut(PaidCut):
    def tree(self, t, oldflags):
        k = t.tip.k
        if not k % 2:
            return super().tree(t, oldflags)
        rank = k // 2
        use = oldflags[: rank + 1]
        assert len(use) == rank + 1
        raw, H = t.tip.core
        active = False
        out = ()
        W = (g.EMPTY, g.EMPTY)
        for p, h in raw:
            D, W = W, self.add(W, h)
            hit_now = use[p] and self.le(self.low, W) and self.le(W, self.s)
            if hit_now and self.le(self.low, D):
                self.st["avoided"] += 1
                hit_now = False
            if hit_now and self.pure:
                self.st["pure"] += 1
                return g.Tree(g.Tip(k, (out + ((p, self.base),), ()))), True
            d, v = g.split(h)
            part, hit = self.packet(v, use)
            if hit:
                self.st["through_fee"] += 1
                return g.Tree(g.Tip(k, (out + ((p, g.up(d, part)),), ()))), True
            out += ((p, h),)
            if hit_now:
                self.st["pay"] += 1
                return g.Tree(g.Tip(k, (out, ()))), True
            if use[p] and not self.le(W, self.s):
                active = True
        post, hit = self.group(H, use + (active,))
        if hit:
            return g.Tree(g.Tip(k, (raw, post))), True
        low, hit = self.packet(t.low, use)
        if hit:
            return g.Tree(t.tip, low), True
        return t, False


def example():
    """首父转账路径缺失时，直接照抄正纯截点可能把末裸提高。"""
    from collections import Counter

    z = g.Tree(g.Tip(5, (((2, g.highest(1)), (1, g.EMPTY)), ())))
    u = g.Tree(g.Tip(3, (((1, g.EMPTY),), (z,))))
    r = g.Tree(g.Tip(1, (((0, g.up(2)),), (u,))))
    t = (r,)
    state = Counter()
    bare = (g.up(1),)
    word, hit = Cut(False, 0, bare, state)(t)
    assert word == t and not hit and state["avoided"] == 1
    larger, hit = PaidCut(False, 0, bare, Counter())(t)
    assert hit and g.packets(False, g.Packet(larger), g.Packet(t)) > 0
    return state


if __name__ == "__main__":
    print(example())
