"""任意深共用分叉树后再加根叶及末根块的直接退出。"""

from __future__ import annotations

from dataclasses import dataclass
from itertools import pairwise

from experimental.deep_tree import B, DeepTree
from experimental.fork_rows import letter
from full import grades as gr
from full import weak_y as w
from full.embedding import bt_standard


@dataclass(frozen=True)
class Tail:
    tree: DeepTree
    leaves: tuple[int, ...] = ()
    stop: int = 0

    def __post_init__(self):
        if self.stop not in (-1, 0, 1, 2):
            raise ValueError
        if (
            self.leaves
            and not 3 <= self.leaves[-1] <= self.leaves[0] <= self.tree.d + 3
        ):
            raise ValueError
        if any(x < y for x, y in pairwise(self.leaves)):
            raise ValueError

    def plain(self):
        a, f = self.tree.make()
        y = w.decode(a) + self.leaves
        f += tuple(((0, letter(len(f) + i, k - 2)),) for i, k in enumerate(self.leaves))
        return y, f

    def terms(self):
        y, f = self.plain()
        if self.stop == -1:
            g = max(i for i, c in enumerate(f) if c and c[0][0] == 0)
            h = self.leaves[-1] if self.leaves else self.tree.d + 3
            y += (h + 1,)
            f += (((g, B),),)
        elif self.stop:
            y += (self.stop,)
            f += ((),) if self.stop == 1 else (((0, B),),)
        b = gr.decode(f)
        if not w.standard(y) or not bt_standard(b):
            raise ValueError("末叶或末根块退出受阻")
        return y, b

    def at(self, bt):
        return self.terms()[int(bt)]

    def label(self):
        return (
            self.tree.label()
            + ";"
            + ",".join(map(str, self.leaves))
            + ";"
            + str(self.stop)
        )

    @classmethod
    def parse(cls, s):
        a, l, r = s.split(";")
        return cls(
            DeepTree.parse(a), tuple(map(int, l.split(","))) if l else (), int(r)
        )

    @classmethod
    def read(cls, bt, t):
        if len(t) < 3:
            return None
        try:
            if bt:
                q = gr.encode(t, check=False)
                d = q[1][0][1][0]
                last = q[-1]
                end = (
                    1
                    if not last
                    else (
                        (2 if not last[0][0] else -1)
                        if len(last) == 1 and last[0][1] == B
                        else 0
                    )
                )
                n = len(q) - int(bool(end))
                s = n
                leaves = []
                while s > 2 and len(q[s - 1]) == 1 and q[s - 1][0][0] == 0:
                    k = q[s - 1][0][1][0] + 1
                    if k > d + 1 or q[s - 1][0][1] != letter(s - 1, k):
                        break
                    leaves.append(k + 2)
                    s -= 1
                a = DeepTree.read(True, t[:s])
                if a:
                    c = cls(a, tuple(reversed(leaves)), end)
                    if c.at(bt) == t:
                        return c
                return None
            ends = (t[-1],) if t[-1] <= 2 else (0, -1)
            for end in ends:
                n = len(t) - int(bool(end))
                j = n
                while j > 2 and 2 < t[j - 1] <= t[1]:
                    j -= 1
                a = DeepTree.read(False, t[:j])
                if a:
                    try:
                        c = cls(a, t[j:n], end)
                        if c.at(False) == t:
                            return c
                    except ValueError:
                        pass
        except (ValueError, IndexError, TypeError, ArithmeticError):
            pass
        return None


def translate(t, bt=False):
    z = Tail.read(bt, t)
    if not z:
        raise ValueError
    return z.at(not bt)
