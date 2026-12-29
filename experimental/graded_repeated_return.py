"""一个带任意长末高转交和任意多完整返回周期的双向参数式。

这是按实付候选推导的显式子族。双方只从各自六个参数写出，不在参数式里调用
另一方向的转换器。audit 才拿通用候选作交叉复核。
"""

from collections import Counter
from dataclasses import dataclass
from full import weak_y as w, double_code as dc, template_self as ts
from low.native_bt import _word

L = w.extend((), 0, 0)
B = w.extend((), 1, 0)


def dual(z, p):
    return ((z, ()), (p, ()))


@dataclass(frozen=True)
class Return:
    a: int
    d: int
    k: int
    t: int
    b: int = -1
    n: int = 1

    def __post_init__(self):
        if not (1 <= self.d <= self.a and self.k >= 1 and self.n >= 1 and self.b >= -1):
            raise ValueError("层数、转交数或返回次数越界")
        if not (0 <= self.t < self.d if self.b < 0 else 1 <= self.t <= self.d):
            raise ValueError("末费用次数越界")

    def table(self):
        q = 3
        H = w.extend((), 2, self.a)
        addr = lambda j: w.extend((), q, j)
        g = (L, B, H)
        A = [(), (L,), (L, B), g, g + (addr(self.d),)]
        # 先连续付到同一 H，随后每次让一枚更早父收到它。
        for _ in range(self.k):
            A.append(g + (H,) * (len(A) - q))
        for i in reversed(range(self.k)):
            m = q + i
            old = g + (H,) * i + ((H if i else addr(0)),)
            A.append(
                old + tuple(w.extend(H, j, self.a - 1) for j in range(m + 1, len(A)))
            )
        # 纯件直接返回。非纯件由这份主价收下 b 个空副列。
        base = g + ((),) * (len(A) - q)

        def sibling(j, tail=()):
            return g + (addr(j),) + base[q + 1 :] + tail

        A.append(sibling(self.t))
        if self.b >= 0:
            for i in range(self.b):
                A.append(sibling(1, (L,) + ((),) * i))
            A.append(sibling(0, (L,) + ((),) * self.b))
        width = len(A) - 1 - q
        for index in range(1, self.n):
            offset = index * width
            root = A[q + offset]
            for c in A[q + 1 : q + width + 1]:
                prefix = tuple(min(x, H) for x in root) if c[q] == H else root
                A.append(prefix + tuple(w.moved(x, q, offset) for x in c[q:]))
        A.append(A[-1] + (w.extend((), len(A) - 1, 0),))
        return tuple(A)

    def head(self):
        return w.decode(self.table(), check=False)[2:]

    def y(self, check=True):
        return ts.crown(dc.decode(False, (self.head(),), check=check), check=check)

    def bt(self):
        a, d, k, t, b, n = self.a, self.d, self.k, self.t, self.b, self.n

        def pure(z, j):
            return (dual(z, z),) * j

        def K(z, j, p):
            return pure(z, j) + (dual(z, p),)

        def charge(z):
            return pure(z, t) if b < 0 else pure(z, t - 1) + (((z, ()),),) * (b + 1)

        def lower(z):
            return charge(z) if b >= 0 or t == 0 else K(z, t - 1, 0)

        out = [
            (),
            ((0, pure(1, a)), (0, K(1, d - 1, 0)))
            + ((0, pure(1, d - 1)),) * int(d > 1)
            + ((0, ()),),
        ]
        for j in range(2, k + 1):
            out.append(((j - 1, pure(j, a)),))
        r = k + 1
        middle = ((k, K(r, a - 1, k)),) + ((k, pure(r, a - 1)),) * (1 + int(a > 1))
        middle += tuple((i, pure(r, a - 1)) for i in reversed(range(1, k)))
        out.append(
            middle + ((0, pure(r, a)),) + ((0, charge(r)),) * (n - 1) + ((0, lower(r)),)
        )
        out.append(((0, pure(r + 1, a)),) + ((0, charge(r + 1)),) * n)
        out.append(
            ((r + 1, pure(r + 2, a)),) + ((r + 1, charge(r + 2)),) * n + ((r + 1, ()),)
        )
        return tuple(out)


def from_bt(t):
    try:
        z = len(t) - 2
        H = t[-2][1][1]
        p = 0
        while p < len(H) and H[p] == dual(z, z):
            p += 1
        v = Return(
            len(t[1][0][1]),
            len(t[1][1][1]),
            len(t) - 4,
            p + int(p < len(H)),
            len(H) - p - 1,
            len(t[-2]) - 1,
        )
    except (IndexError, TypeError, ValueError):
        raise ValueError("不属于重复返回族") from None
    if v.bt() != t:
        raise ValueError("不属于重复返回族")
    return v


def from_y(y):
    try:
        blocks = dc.encode(False, ts.open_crown(tuple(y)))
        if len(blocks) != 1:
            raise ValueError
        A = w.encode((1, 2) + blocks[0], check=False)
        H = A[3][2]
        k = 0
        while A[5 + k][-1] == H:
            k += 1
        f = 5 + 2 * k
        b = -1
        if A[f + 1][f] == L:
            b = 0
            while A[f + b + 1][3] == w.extend((), 3, 1):
                b += 1
        z = f + b + 1
        v = Return(
            w.degree(H),
            w.degree(A[4][3]),
            k,
            w.degree(A[f][3]),
            b,
            (len(A) - 5) // (z - 3),
        )
    except (TypeError, IndexError, ValueError, ZeroDivisionError):
        raise ValueError("不属于重复返回族") from None
    if v.table() != A or v.y() != tuple(y):
        raise ValueError("不属于重复返回族")
    return v


def audit(a=2, kmax=3, nmax=3):
    from . import graded_letters as g

    c = Counter()
    for d in range(1, a + 1):
        for k in range(1, kmax + 1):
            for b in (-1, 0, 2):
                for t in range(0 if b < 0 else 1, d if b < 0 else d + 1):
                    yp = bp = ()
                    for n in range(1, nmax + 1):
                        family = Return(a, d, k, t, b, n)
                        y = family.y()
                        v = family.bt()
                        assert from_y(y) == from_bt(v) == family
                        assert yp < y and bp < v
                        yp, bp = y, v
                        assert g.predict(y) == v and g.invert(v) == y
                        c["cases"] += 1
                        c["max_atoms"] = max(c["max_atoms"], len(tuple(_word(v))))
                        c["max_digits"] = max(c["max_digits"], len(y))
                        c["max_entry"] = max(c["max_entry"], max(y))
    return c


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))
