"""后面的叶可缩短其实际使用的高位前段。"""

from dataclasses import dataclass

from experimental.sibling_mix import Block, Series, SiblingMix, one
from full import weak_y as w


@dataclass(frozen=True)
class SiblingPrefix(SiblingMix):
    def __post_init__(self):
        t = self.types
        if not t:
            raise ValueError("需要非空序列")
        Series(self.d, t)
        pre = t[0].q(0)
        for q in t:
            if q.high(self.d) or q.m > len(pre) or q.q(0)[:-1] != pre[: q.m - 1]:
                raise ValueError("要求常规组，且高位按共同前缀收短")
            pre = q.q(0)

    def table(self):
        h = self.types[0].q(0)
        return (
            ((),)
            + tuple((one(0, self.d + 1),) + h[:i] for i in range(self.width))
            + tuple(
                (one(0, q.r + 1),) + q.q(0) + ((),) * (self.width - q.m + j)
                for j, q in enumerate(self.types)
            )
        )

    @classmethod
    def read(cls, bt, t):
        if bt:
            return super().read(bt, t)
        try:
            a = w.encode(t, check=False)
            d = t[1] - 3
            j = 1
            while j + 1 < len(a) and a[j + 1][-1]:
                j += 1

            def read(c):
                h = tuple(t for t in c[1:j] if t)
                return Block.from_q(0, w.degree(c[0]) - 1, h)

            z = cls(d, tuple(map(read, a[j:])))
            if z.at(bt) == t:
                z.terms()
                return z
        except (IndexError, TypeError, ArithmeticError, ValueError):
            pass
        return None


def translate(t, bt=False):
    z = SiblingPrefix.read(bt, t)
    if z is None:
        raise ValueError("未匹配高位前段")
    return z.at(not bt)
