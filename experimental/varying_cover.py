"""递归树每处改换根表，逐位检查覆盖。"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from random import Random

from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import _word, reachable

from .marked_flat_cover import Walk, mc
from .marked_tree_cover import Box, Lane, Proof, Zone
from .varying_checks import samples
from .varying_tree import Chart, Node, Row, mf


@dataclass(frozen=True)
class Part(Box):
    front: tuple


def width(Y):
    if not Y:
        return 1
    return 1 + len(Y.labels) + sum(width(v) for W, v in Y.rows)


class Variable(Proof):
    def width(self, rows, q):
        return width(Node(q.front, rows))

    def stash_box(self, q, V, T):
        return Part(V, T, q.front) if T or q.front else None

    def enter(self, W, F):
        return Part(W, F.rows, F.labels)

    def real(self):
        z = self.z
        shell = mc.View(z, self.names)
        a = []
        for i, x in enumerate(z.Y):
            tag = z.d[i]
            if isinstance(tag, Part):
                p = i - 1
                s = z.small(p)
                t = list(z.T[:i])
                marked = {}
                node = Node(tag.front, tag.rows)
                node.build(t, marked, p, tag.base)
                y = w.decode(tuple(t), check=False)
                for j in range(p, len(t)):
                    if j > p:
                        a.append(y[j])
                    if j in marked:
                        a.extend(mf.marks(marked[j], *mf.reference(t, j, s)))
            elif i in z.U and z.closed_bag(z.U[i]):
                a.extend(e + x - 1 for e in shell.bag(z.U[i]))
            else:
                a.append(x)
        return tuple(a)

    def show_last(self):
        h = self.z.d[-1]
        assert h.front
        a = Walk(self.z, Chart(h.front), self.names).show_last()
        return type(self)(a.z, self.P, self.names)


def start(y, b, n, st, check=False):
    reserve = 3 + max(map(len, y.words()))
    t = b.bt()
    z = Zone(
        (0, (-1, reserve), Lane((0, 0), 0), Part((0, 0), y.rows, y.labels)),
        (1, 2, 4, 8),
        t,
        [(0,), (0,), (0,), (len(t) - 1,)],
    )
    names = {
        mc.fee(mf.thin(r.material)): mf.thin(r.material)
        for r in y.specs()
        if r.material
    }
    D = min(r.d for r in y.specs())
    u = Variable(z, Chart((Row(D),)), names)
    assert u.real() == y.raw()
    v = u.open(n, st, initial=True, check=check)
    v.z.audit(D, st)
    assert v.real() == w.step(y.raw(), n, check=False)
    if check:
        assert reachable(t, v.z.B)
    return v


def run(d, N, seed=1357, steps=100, mode=2):
    rng = Random(seed)
    st = Counter()
    for i, (y, b) in enumerate(samples(d,N,seed,False,mode)):
        if not bt_standard(b.bt()):
            continue
        n = rng.randrange(3)
        path = [n]
        try:
            s = start(y, b, n, st, i % 30 == 0)
            for _ in range(steps):
                v = s.z
                if not v.Y:
                    break
                size = len(tuple(_word(v.B)))
                if size > 980:
                    break
                n = (
                    rng.choice([0] * 7 + [1, 1, 2])
                    if size < 190 and len(v.Y) < 60
                    else 0
                )
                path.append(n)
                s = s.step(n, st, check=st["total"] % 183 == 1 and size < 130)
        except Exception:
            print("FAIL", y, b, path, flush=True)
            raise
    print(d, st, flush=True)


if __name__ == "__main__":
    import sys

    run(*map(int, sys.argv[1:]))
