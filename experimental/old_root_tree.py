"""旧号 0 在次内层再次付费。所有 B 都用 full.grades 次数表。
见 old_root_tree.md。这里实现严格上界的逐支转移，不声明等秩。
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cached_property, lru_cache

from experimental.epfinite import grade
from experimental.epfinite import raw as packet
from experimental.m_open import bare, bt, bt_standard
from experimental.multik import point
from full import weak_y as w
from full.normal_y import normalize
from full.ordinal_y import is_thin
from low.native_bt import bt_step, reachable


def raw(d, j=None):
    j = grade(d, j)
    return packet(d, j) + (j + 8, j + 10)


def lift_y(d, j, T):
    return packet(d, j) + tuple(a + j + 7 for a in T)


def target(d, j=None):
    j = grade(d, j)
    return ((), ((0, (d, (((1, bare), (0, (j, (((2, bare), (0, bare)),)))),))),))


def letter(z, j, b):
    """L_j ψ_z(1+ρ(b))，在压缩后的宿主 z 上装入。"""
    u = (((),) + b) if not any(b) else b
    return j, tuple(c or ((z, bare),) for c in bt._move(u, lambda p: p + z + 1))


def lift_b(d, j, b):
    return ((), ((0, (d, (((1, bare), (0, letter(2, j, b))),))),))


def D(x, p, d, h, j, b):
    return d, (((x, bare),) + ((p, letter(x + 1, j, b)),) * h,)


def rep(d, n, j, b):
    f = [()]
    for i in range(n + 1):
        l = 3 * n - 2 * i + 5
        p = len(f)
        q = p + 1
        g = p + 2
        v = p + 3
        r = p + 3
        J = d, (D(g, p, d, l - 1, j, b)[1][0], ((v, D(v + 1, v, d, l, j, b)),))
        f.extend(
            [
                ((p - 1, D(p, p - 1, d, l, j, b)),),
                ((p, D(q, p, d, l, j, b)),),
                ((q, D(g, p, d, l, j, b)), (q, J)),
                ((p, D(r, p, d, l - 1, j, b)),),
            ]
        )
    return tuple(f)


def verify(s, z, n, check):
    assert w.step(s.real(), n, check=False) == z.real()
    assert z.B < s.B
    if check:
        assert bt_standard(bt.decode(z.B)) and reachable(bt.decode(s.B), bt.decode(z.B))


@lru_cache(maxsize=1024)
def low_b(t):
    """可选的低段真标签。仅用于另选起始材料，主定理不需要跨侧对照。"""
    if not any(i != 1 for i in t):
        return ((),) * len(t)
    from low.bridge import to_BT

    return bt.encode(to_BT(normalize(t)))


@dataclass
class Leaf:
    T: tuple = (1,)

    def __post_init__(self):
        if not is_thin(self.T):
            raise ValueError("需要薄森林")

    def real(self):
        return self.T

    @cached_property
    def B(self):
        return low_b(self.T)

    def move(self, n, *, check=False, audit=True):
        if not self.T:
            raise ValueError("空词没有严格下支")
        z = Leaf(w.step(self.T, n, check=False))
        if audit:
            verify(self, z, n, check)
        return z, "seed"


@dataclass
class Lift:
    """下层只需给出严格下降及真 BT 上界，毋须等秩假设。"""

    d: int
    j: int
    child: object

    def __post_init__(self):
        grade(self.d, self.j)
        if not self.child.real() or not is_thin(self.child.real()):
            raise ValueError("需要非空薄森林")
        if self.child.B >= target(self.d, self.j):
            raise ValueError("下层指定项必须严格低于 E_j")

    def real(self):
        return lift_y(self.d, self.j, self.child.real())

    @cached_property
    def B(self):
        return lift_b(self.d, self.j, self.child.B)

    def move(self, n, *, check=False, audit=True):
        t, kind = self.child.move(n, check=check, audit=audit)
        if self.child.real()[-1] == 1:
            from experimental.old_root_cover import make

            v = make(self.d, n, self.j, t, check=check)
            kind = "open"
        else:
            v = Lift(self.d, self.j, t)
            kind = "inner/" + kind
        if audit:
            verify(self, v, n, check)
        return v, kind


def branch(d, n, j=None):
    """给 Z_j 的第 n 支一个可继续任意取支的对象。"""
    if type(n) != int or n < 0:
        raise ValueError("支号须为非负整数")
    j = grade(d, j)
    u = Leaf()
    for _ in range(n + 1):
        u = Lift(d, j, u)
    return u


def check(dmax=3, nmax=4):
    cases = 0
    for d in range(dmax + 1):
        for j in range(d + 1):
            x = raw(d, j)
            b = target(d, j)
            assert bt_standard(bt.decode(b))
            assert w.standard(normalize(x)) and normalize(x) == point(d, 2) + x[6:]
            if j == d:
                assert reachable(
                    bt.decode(bt.step(((), ((0, (d + 1, ())),)), 2)), bt.decode(b)
                )
            prev = bt.step(b, 0)
            for n in range(nmax + 1):
                upper = bt.step(b, n + 1)
                assert lift_b(d, j, prev) == upper
                assert bt_step(bt.decode(b), n + 1) == bt.decode(upper)
                prev = upper
                v = branch(d, n, j)
                assert w.step(x, n, check=False) == v.real()
                assert v.B < upper and reachable(bt.decode(upper), bt.decode(v.B))
                small = rep(d, n, j, ())
                limit = bt.step(lift_b(d, j, ((),)), 3 * n + 6)
                assert small < limit and reachable(bt.decode(limit), bt.decode(small))
                cases += 1
    return cases


if __name__ == "__main__":
    print(check())
