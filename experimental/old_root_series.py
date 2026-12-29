"""R₂ 以后任意多组独立材料的共同严格上界。入口返回 full.grades 次数表。"""

from __future__ import annotations

from dataclasses import dataclass

from experimental.epfinite import grade
from experimental.epfinite import raw as packet
from experimental.m_open import bare, bt, bt_standard, key, reachable
from experimental.old_root_tree import Leaf, letter
from experimental.old_root_tree import target as ceiling
from full import weak_y as w
from full.ordinal_y import is_thin
from low.native_bt import bt_step


@dataclass(frozen=True)
class Cell:
    """child 必须有 real()、B 及 move，满足 old_root_tree.md §1 的假设。"""

    j: int
    child: object

    @property
    def B(self):
        return self.child.B

    def at(self, x):
        return letter(x, self.j, self.child.B)

    def real(self):
        return self.child.real()

    def move(self, *args, **kw):
        z, t = self.child.move(*args, **kw)
        return Cell(self.j, z), t

    @property
    def key(self):
        return key(0, self.at(0))


@dataclass(frozen=True)
class Series:
    d: int
    seq: tuple[Cell, ...]
    short: bool = False

    def __post_init__(self):
        if not self.seq:
            raise ValueError("要求至少一件")
        for c in self.seq:
            grade(self.d, c.j)
            if not is_thin(c.real()) or c.B >= ceiling(self.d, c.j):
                raise ValueError("需要薄森林和低于该次上界的指定项")
        if any(a.key < b.key for a, b in zip(self.seq, self.seq[1:])):
            raise ValueError("各件附高必须依次不增")

    def lead(self):
        return self.seq[0].key

    def raw(self, tail=0):
        if tail not in (0, 1, 2):
            raise ValueError("末次附加量只能是 0、1 或 2")
        f = list(packet(self.d, 0)[:-1])
        for u in self.seq:
            f.append(u.j + 5)
            f.extend(i + u.j + 7 for i in u.real())
        if tail:
            f.append(self.seq[-1].j + 5 + tail)
        return tuple(f)

    def D(self, x, p, l):
        if l < 0:
            return self.d, ()
        row = ((x, bare), (p, self.seq[0].at(x + 1)))
        if self.short:
            return self.d, (row,)
        return self.d, (row, ((x + 1, self.D(x + 2, x + 1, l - 1)),))

    def endpoint(self):
        """被严格压低的母项。"""
        v = self.seq[0].at(2)
        if self.short:
            return ((), ((0, self.D(1, 0, 0)), (0, bare)))
        return ((), ((0, (self.d, (((1, bare), (0, v), (0, bare)),))),))

    def branch(self, n):
        if type(n) != int or n < 0:
            raise ValueError("需要非负支号")
        if self.short:
            return ((),) + tuple(
                ((x - 1, self.D(x, x - 1, 0)),) for x in range(1, n + 1)
            )
        return ((), ((0, self.D(1, 0, n - 1)),))

    def bound(self):
        return self.branch(3 if self.short else 4)

    def initial(self):
        def fee(x):
            if self.short:
                return self.d, (((x, bare), (1, bare)),)
            return self.D(x, 1, 1)

        return (
            (),
            ((0, self.D(1, 0, 2)),),
            ((1, self.D(2, 1, 2)),),
            ((2, self.D(3, 1, 2)), (2, self.D(3, 1, 1))),
        ) + tuple(((1, fee(x)),) for x in range(4, 4 + len(self.seq)))

    def the_literal_guess(self):
        v = tuple((0, z.at(2)) for z in self.seq)
        return ((), ((0, (self.d, (((1, bare),) + v,))),))

    def start(self, *, tail=0, n=0, check=False):
        """tail=0 给出全词的覆盖，其余给带附加末位的第 n 支覆盖。"""
        from experimental.old_series_cover import build

        if type(n) != int or n < 0 or tail not in (0, 1, 2) or tail == 0 and n:
            raise ValueError("只有额外末位可指定支号，须为非负整数")
        if tail == 1:
            z = Series(self.d, self.seq + self.seq[-1:] * n, self.short).start(
                check=check
            )
        elif tail == 2:
            v = build(self, check=check)
            z = v.start_two(n, check=check)
            assert z.B < v.B
        else:
            z = build(self, check=check)
        assert z.real() == (
            w.step(self.raw(tail), n, check=False) if tail else self.raw()
        )
        assert z.B < self.bound()
        return z


def simple(d, seq, *, short=False):
    """(次数,材料) 顺次给出，整数材料 t 表示 t 枚空根，也可给闭初段的薄词。"""
    u = tuple(
        Cell(j, Leaf((1,) * t if type(t) == int and t >= 0 else tuple(t)))
        for j, t in seq
    )
    return Series(d, u, short)


def verify(dmax=3):
    stats = 0
    for d in range(dmax + 1):
        for j in range(d + 1):
            for seq in [
                ((d, 0), (j, 0)),
                ((d, 2), (j, 1), (0, 0)),
                ((d, (1, 2, 4)), (j, (1, 2)), (j, 3)),
            ]:
                for shorter in [False, True]:
                    t = simple(d, seq, short=shorter)
                    b = t.endpoint()
                    u = t.bound()
                    x = t.start(check=True)
                    literal = t.the_literal_guess()
                    assert bt_standard(bt.decode(literal))
                    assert bt_standard(bt.decode(b))
                    assert bt.decode(u) == bt_step(bt.decode(b), 3 if shorter else 4)
                    assert x.B < u < b < literal and reachable(
                        bt.decode(literal), bt.decode(b)
                    )
                    stats += 1
    return stats


if __name__ == "__main__":
    print(verify())
