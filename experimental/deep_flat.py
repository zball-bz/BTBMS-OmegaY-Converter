"""任意层变价分叉树后接任意多个正末纯词独立列。"""

from __future__ import annotations

from dataclasses import dataclass

from experimental.deep_tree import DeepTree, write_y
from experimental.flat_words import Flat, child, emit, read, terminal
from full import weak_y as w
from full.embedding import bt_standard


def output(tree, rows, V=()):
    flat = [()]
    emit(flat, 0, V, rows)
    parents = {w.bad_root(c) for c in flat[1:]}
    cols = []
    pos = []
    for j, c in enumerate(flat):
        pos.append(len(cols))
        if j:
            p = w.bad_root(c)
            child(cols, pos[p], w.degree(c[p]))
        else:
            cols.append(())
        if not j or j in parents:
            write_y(cols, pos[-1], tree.roots)
    return tuple(cols)


def project(tree, cols):
    width = len(tree.make()[0]) - 1
    z = [()]
    loc = {0: 0}
    k = width + 1
    while k < len(cols):
        p = w.bad_root(cols[k])
        q = loc[p]
        loc[k] = child(z, q, w.degree(cols[k][p]))
        if k + 1 < len(cols) and cols[k + 1][k] == w.extend((), k, tree.d + 1):
            k += width
        k += 1
    if k != len(cols):
        raise ValueError
    u = read(w.decode(tuple(z)))
    if u:
        return u.rows
    raise ValueError


@dataclass(frozen=True)
class Packed:
    tree: DeepTree
    rows: tuple

    def __post_init__(self):
        Flat(self.rows)
        if self.rows[0][0] > self.tree.d or not all(t[-1] > 0 for t in self.rows):
            raise ValueError

    def label(self):
        return (
            self.tree.label() + ";" + "/".join(",".join(map(str, w)) for w in self.rows)
        )

    @classmethod
    def parse(cls, s):
        t, r = s.split(";")
        return cls(
            DeepTree.parse(t),
            tuple(tuple(map(int, v.split(","))) for v in r.split("/")),
        )

    def terms(self):
        _, b = self.tree.terms()
        y = w.decode(output(self.tree, self.rows))
        b += tuple(terminal(v, 0, k) for k, v in enumerate(self.rows, len(b)))
        if not w.standard(y) or not bt_standard(b):
            raise ValueError("整项不标准")
        return y, b

    def at(self, bt):
        return self.terms()[int(bt)]

    @classmethod
    def read(cls, bt, t):
        if len(t) < 3:
            return None
        try:
            if bt:
                j = len(t)
                while j > 2 and t[j - 1]:
                    v = tuple(len(h) for _, h in t[j - 1])
                    if not v[-1] or t[j - 1] != terminal(v, 0, j - 1):
                        break
                    j -= 1
                if j == len(t):
                    return None
                rows = tuple(tuple(len(h) for _, h in c) for c in t[j:])
                tree = DeepTree.read(True, t[:j])
                if not tree:
                    return None
            else:
                j = next((i for i in range(2, len(t)) if t[i] < t[1]), len(t))
                if j == len(t):
                    return None
                tree = DeepTree.read(False, t[:j])
                if not tree:
                    return None
                rows = project(tree, w.encode(t, check=False))
            z = cls(tree, rows)
            if z.at(bt) == t:
                return z
        except (IndexError, KeyError, TypeError, ArithmeticError, ValueError):
            pass
        return None


def translate(t, bt=False):
    z = Packed.read(bt, t)
    if not z:
        raise ValueError
    return z.at(not bt)
