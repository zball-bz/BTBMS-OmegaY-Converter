"""检查第 0 块中紧前借价者与另一主列一起退价的三个实例。"""

from full import weak_y as wy

from . import query_price as qp
from .ladder import Projection
from .ordinary_check import direct_le


def check(y):
    assert wy.standard(y)
    P = Projection(y)
    U = P.raw()
    p = P.mark[-1]
    c = len(y) - 2
    G = c - 1
    q = P.mark[G]
    prev = G - 1
    assert p >= 0 and not P.parents[p] and q >= 0
    assert P.parents[c] == (G,) and P.mark[c] < 0 and P.active(c, 0)
    assert P.mark[prev] < 0 and P.names[prev][-1] == q
    assert P.rate(G) == (P.K(q), True, c)
    assert P.price(prev, len(P.names[prev]) - 1) == P.K(q)
    ideal = U[:-1] + (((G, ()),), ((p, ()),))
    top = qp.normalize(U, verify=True)
    width = len(y) - 1 - p
    for n in range(1, 5):
        z = wy.step(y, n)
        L = Projection(z)
        B = L.raw()
        I = (((len(z), ()),),)
        assert L.rate(G) == (I, False, c)
        assert L.price(prev, len(L.names[prev]) - 1) == I
        assert direct_le(B[: len(ideal)], ideal)
        assert qp.normalize(B, verify=True) < top
        for i in range(1, n):
            assert L.rate(G + i * width)[1]
    print(y, "首块退价主列", G, "借价点", prev, "主根", q)


if __name__ == "__main__":
    for sample in (
        (1, 3, 4, 3, 4, 3),
        (1, 3, 4, 7, 9, 7, 8, 3),
        (1, 3, 4, 7, 11, 7, 8, 3),
    ):
        check(sample)
