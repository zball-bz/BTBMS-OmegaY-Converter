"""逐位核查 BT 真支在另一侧的记录次数，可以新增与原正次隔得任意远的一格。"""

from __future__ import annotations
from full import weak_y as w, grades as gr, grade_order_y as gy
from full.embedding import bt_standard
from low.native_bt import bt_step
from experimental import graded_letters as g, grade_gap as gap

Y = (1, 7, 8, 2, 9, 15, 67, 715, 3563)
Z = (
    (1, 7, 8, 2, 9, 15, 67, 715, 3532, 39, 151, 1047, 5196, 151, 1047),
    (
        1,
        7,
        8,
        2,
        9,
        15,
        67,
        715,
        3562,
        12787,
        46106,
        172125,
        39,
        151,
        1047,
        5230,
        19893,
        71642,
        261337,
        19893,
        71642,
    ),
)


def matrix(D=5):
    assert D >= 5
    C = gr.BARE
    L = (D - 1, ())
    J = (1, ())

    def K(x):
        return (D - 1, (((x, C), (0, C)),))

    return (
        (),
        ((0, K(1)), (0, L)),
        ((1, K(2)), (1, L), (1, C), (1, C)),
        ((2, K(3)), (2, J), (1, C)),
        ((1, K(4)), (1, L), (1, C)),
        ((4, K(5)), (4, L), (4, C), (4, C)),
        ((5, K(6)), (5, J), (1, L), (1, C)),
    )


def strict(y):
    r = {0, 1}
    found = []
    for i, c in enumerate(w.encode(y)):
        for j, h in gy.records(c):
            for p, d in w.pairs(h):
                r.add(d)
                if d == 2:
                    found.append((i, j, w.pairs(h)))
    return r, found


def audit(D=5, nmax=1):
    B = gr.decode(matrix(D), check=True)
    assert bt_standard(B)
    f = lambda d: d + (D - 5) * (d >= 4)

    def verify(b, y, r):
        assert g.invert(b, check=True) == y
        assert g.predict(y, check=True) == b
        assert w.decode(w.encode(y)) == y
        V, found = strict(y)
        assert V == r
        assert set(gap.active(gr.encode(b))) - {0} == {1, D - 1, D}
        return V, found

    y = gy.rename(Y, f)
    R, _ = verify(B, y, {0, 1, D - 1, D})
    print("D", D, "Y", y, "R", sorted(R))
    for n in range(nmax + 1):
        b = bt_step(B, n)
        assert gr.encode(b) == gr.step(matrix(D), n)
        if n == 0:
            assert b == B[:-1]
        v = gy.rename(Z[n], f) if n < 2 else g.invert(b, check=True)
        W, F = verify(b, v, R | {2})
        assert W - (R | {d - 1 for d in R if d}) == {2}
        print(
            "n", n, "columns", len(b), "length", len(v), "R", sorted(W), "first", F[0]
        )


if __name__ == "__main__":
    import sys

    audit(*map(int, sys.argv[1:]))
