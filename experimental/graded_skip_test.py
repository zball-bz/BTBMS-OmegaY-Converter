"""相同实额被扣掉一次，最低接可以在中间把真主点和供给点分开。

最后一位等于预报和严格多一两个版本，独立给出相对 Y、未撤档和已撤档物理列。
"""

from collections import Counter
from dataclasses import dataclass

from full import double_code as dc
from full import template_self as ts
from full import weak_y as w
from full.embedding import bt_standard

from . import graded_letters as g
from . import graded_static as ph
from .graded_first_local import active, audit, good
from .graded_low_surface import raw
from .graded_scope import Scope
from .physical_image import supports
from .physical_low_image import check_low
from .physical_paid_return import inspect


def L(u, d):
    return (((u, ()), (u, ())),) * d


def J(u, d):
    return L(u, d - 1) + (((u, ()),),)


@dataclass(frozen=True)
class Step:
    d: int
    t: int
    x: int
    private: bool

    def __post_init__(self):
        if self.x not in (0, 1) or not 0 <= self.t < self.d:
            raise ValueError("越界")

    def head(self, bad=False):
        d, t, x = self.d, self.t, self.x
        q = x + 2
        v = q + 1
        H = w.extend((), 2, d)
        b = w.extend(H, q, d - 1) if x else w.extend((), 2, d - 1)
        prefix = (1, 2, 4, 8 + d) if x else (1, 2, 4)
        A, P = w._unpack(prefix + (1,), False)
        A = list(A[:-1])

        def put(col):
            digit = w._save(P, col, True)
            A.append(col)
            P.append(w._profile(P, col, digit))

        put(A[q] + (H,))
        if self.private:
            h = w.extend(H, v, t + 1) if t + 1 < d else H
            put(tuple(min(a, P[j].floor(h)) for j, a in enumerate(A[v])) + (h,))
        z = len(A)
        put(
            A[q]
            + (b, w.extend(H, v, 0 if self.private else t))
            + (g.L,) * int(self.private)
        )
        a = w._copy(P, A, A[v], q, z - q)
        return w.decode(tuple(A), check=False)[2:] + (w._save(P, a, True) + int(bad),)

    def Q(self, u):
        d, t, x = self.d, self.t, self.x
        low = J(u, t + 1) if self.private else L(u, t)
        K = L(u, d - 1) + (((u, ()), (x, ())),)
        pre = (K,)
        if d > 1 and low <= L(u, d - 1):
            pre += (L(u, d - 1),)
        return pre + (low,)

    def material(self, bad=False, final=False):
        d, x = self.d, self.x
        w = x + 1
        z = x + 2
        out = ((),)
        if x:
            out += (((0, L(1, d)),),)

        def marked(u):
            c = tuple((u - 1, h) for h in self.Q(u))
            if x:
                c += ((0, L(u, d) if bad else J(u, d)),)
            return c

        out += (marked(w),)
        if not final:
            out += (marked(z),)
        end = w + 1 if final else z + 1

        def charge(h):
            return (end - 1, h)

        if x:
            if bad:
                out += ((charge(L(end, d)), charge(())),)
        elif bad:
            out += ((charge(J(end, d + 1)),),)
        else:
            a = J(end, d)
            vals = tuple(charge(h) for h in self.Q(end) if h >= a)
            out += (vals + (charge(a),),)
        return out

    def verify(self, c):
        good_h = self.head()
        bad_h = self.head(True)
        q = self.x + 2
        y = (1, 2) + bad_h
        z = len(y) - 2
        assert good((1, 2) + good_h, 2) and not good(y, 2)
        _, p = active(y, z + 1)
        assert min(v for v in p if v[2] < y[-1])[3:] == (q, z)
        assert any(i == q and j == z and b == y[-1] - 1 for d, a, b, i, j in p)
        a = Counter()
        audit(bad_h, q, z, z + 1, a)
        assert a["skipped"] == 1 and a["skipped_nonempty"] == self.x
        c.update(a)
        for bad, h in [(False, good_h), (True, bad_h)]:
            W = g.yread(h)
            Scope().apply(W)
            assert g.ywrite(W) == h
            T = raw(h)
            check_low(T, Counter())
            U = self.material(bad)
            B = self.material(bad, True)
            assert ((),) + ph.low(T[1:], True) == U
            assert ph.upper(U, True) == B and ph.inflate(B) == T
            assert supports(B) and bt_standard(B) != bad
            if bad:
                assert inspect(U, Counter()) == ((self.x, self.x + 1, self.x + 2),)
            else:
                assert not inspect(U, Counter())
                ordinary = ts.crown(dc.decode(False, (h,)))
                assert g.predict(ordinary) == B and g.invert(B) == ordinary
        c["low_connection"] += int(self.private)


def tests(d=8):
    c = Counter()
    for k in range(1, d + 1):
        for t in range(k):
            for x in (0, 1):
                for p in (False, True):
                    s = Step(k, t, x, p)
                    try:
                        s.verify(c)
                    except Exception:
                        print("failed", s, flush=True)
                        raise
    return c


if __name__ == "__main__":
    import sys

    print(tests(*map(int, sys.argv[1:])))
