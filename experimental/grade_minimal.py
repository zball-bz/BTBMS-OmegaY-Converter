"""同一保序换名下的最小联合代表。证明见 grade_minimal.md。"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise

from full import grade_order_y as r
from full import grades as gr

from . import grade_gap as gap
from . import grade_gap_paths as paths
from . import grade_gap_patterns as patterns
from . import grade_pair as pair
from . import graded_letters as g
from . import record_family as rf


def bt_seed(code):
    """只在 BT 一侧确定要保留的空档。"""
    levels = sorted(gap.b_levels(code))
    marks = tuple(paths.blocked_code(code))
    lower = {t - 1 for t in marks}
    f = {0: 0}
    extra = []
    for p, q in pairwise(levels):
        d = int(p in lower and q > p + 1)
        f[q] = f[p] + 1 + d
        if q > p + 1 + d:
            extra.append((f[q], q - p - 1 - d))
    u = gap.move_bt(code, f.__getitem__)
    return u, tuple(extra), marks


@dataclass(frozen=True, slots=True)
class Minimal(rf.Family):
    forbidden: tuple

    @property
    def components(self):
        """实际次数上的连续段，只有强制不动的相邻边在同一段。"""
        out = []
        p = 0
        for t in self.starts:
            out.append((p, t - 1))
            p = t
        out.append((p, max(self.S | self.R)))
        return tuple(out)

    @classmethod
    def reduce(cls, a, b, marks):
        u = sorted(pair.levels(a) | gap.b_levels(b))
        rank = {t: i for i, t in enumerate(u)}
        M = {rank[k] for k in marks}
        if len(marks) != len(M) or not M.issubset(set(range(2, len(u)))):
            raise ArithmeticError(("分界标记超出实际次数", marks, u))
        cuts = tuple(i for i in range(2, len(u)) if i not in M)
        x = tuple(u[i] - u[i - 1] - 1 for i in cuts)
        z = cls(
            r.move(a, rank), gap.move_bt(b, rank.__getitem__), cuts, tuple(sorted(M))
        )
        if z.table(x) != a or z.bt(x) != b:
            raise ArithmeticError("连续编号没有精确还原两边的名字")
        if any(
            not (l in z.R and l in z.S or l in M or l + 1 in M) for l in range(len(u))
        ):
            raise ArithmeticError("有未标记且只出现于一侧的孤立级")
        if not set(M) <= z.R or not {k - 1 for k in M} <= z.S:
            raise ArithmeticError("标记没有连接正确的两枚级别")
        return z, x

    @classmethod
    def from_y(cls, y, *, check=True):
        y = tuple(y)
        p = patterns.pattern(y)
        a = p.representative()
        h = r.encode(a.y)
        code = gap.move_bt(a.b, gap.expand(a.increments))
        z, x = cls.reduce(r.encode(y), code, p.blocked())
        if z.records != h or z.code != a.b or z.match_y(y) != x:
            raise ArithmeticError("Y 端选出的代表没有去尽空档")
        if check:
            if cls.from_bt(code, check=False) != (z, x):
                raise ArithmeticError("BT 标记未能独立恢复同一代表")
        return z, x

    @classmethod
    def from_bt(cls, code, *, check=True):
        b, extra, marks = bt_seed(code)
        h = r.encode(g.invert(gr.decode(b, check=True)))
        rec = r.move(h, gap.expand(extra))
        z, x = cls.reduce(rec, code, marks)
        if z.records != h or z.code != b or z.match_bt(code) != x:
            raise ArithmeticError("BT 端选出的代表没有去尽空档")
        if check:
            if cls.from_y(pair.fill(rec), check=False) != (z, x):
                raise ArithmeticError("Y 标记未能独立恢复同一代表")
        return z, x
