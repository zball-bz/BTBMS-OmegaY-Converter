"""高次换名、共同参数和混合取支的独立回归。"""

import unittest
from math import comb

from convert import compute
from experimental import branch_window as win
from experimental import gap_family as af
from experimental import grade_gap as gp
from experimental import grade_pair as pair
from experimental import graded_letters as g
from experimental import record_catalogue as rc
from experimental import record_family as rf
from experimental.outer_anchor_checks import check as anchor
from full import grade_order_y as yr
from full import grades as gr
from full import weak_y as w


def example(n):
    return f"(0)(1^(2,2){{{n}}}(2,1),1^(2))(2^(3,2))"


def digits(n):
    return (
        1,
        n + 3,
        n + 4,
        2,
        n + 5,
        n + 8,
        n + 16,
        n + 12,
        5,
        n + 15,
        n + 25,
        n + 60,
        n + 53,
        n + 81,
        n + 92,
    )


class Compression(unittest.TestCase):
    def test_ordinary_agreement(self):
        for y in [
            (),
            (1,),
            (1, 2),
            (1, 4, 12),
            (1, 5, 16),
            (1, 5, 31, 32, 2, 7, 38, 65, 71),
            digits(1),
        ]:
            b = g.predict(y)
            c = gr.encode(b)
            self.assertEqual(c, gp.parse_bt(gp.format_bt(c)))
            self.assertEqual(gp.predict(y), c)
            self.assertEqual(gp.invert(c), y)
            self.assertEqual(pair.invert(c), y)
            self.assertEqual(pair.predict(y), c)

    def test_many_digits(self):
        for n in (2, 5, 10**66, 10**166):
            c = gp.parse_bt(example(n))
            self.assertEqual(pair.invert(c), digits(n))
            self.assertEqual(pair.predict(digits(n)), c)
            self.assertEqual(gp.invert(c), digits(n))
            self.assertEqual(gp.format_bt(c), example(n))

    def test_width_4(self):
        x = gp.parse_bt("(0)(1^(2,2){5})(0)(3^(4,4){4}(4,3),3^(4,4),3)")
        m = {}
        n = {}
        y = gp._to_y(x, m, width=3)
        self.assertEqual(y, gp._to_y(x, n))
        self.assertEqual((m["attempts"], n["attempts"]), (2, 1))
        info = {}
        self.assertEqual(y, pair.invert(x, info=info))
        self.assertEqual(info["spacing"], 2)
        self.assertEqual(
            info["representative_y"], "1,5,31,32,2,7,38,65,71,1,5,6,2,7,11"
        )

    def test_hidden(self):
        u = (1, 5, 31, 32, 2, 7, 38, 65, 71, 1, 5, 6, 2, 7, 11)
        v = (1, 6, 51, 52, 2, 8, 59, 104, 111, 1, 6, 7, 2, 8, 12)
        f = lambda d: d + (d >= 3)
        self.assertEqual(yr.rename(u, f), v)
        self.assertNotEqual(gp.move_y(w.encode(u), f), w.encode(v))
        self.assertEqual(w.pairs(w.encode(v)[7][4]), ((4, 3),))
        self.assertEqual(gp.move_bt(pair.predict(u), f), pair.predict(v))

    def test_bad_syntax(self):
        for z in (
            "(0)(2)",
            "(0)(1^(2,2){0})",
            "(0)(1^(2,2){50}(3))",
            "(0)(1^(2,2)(3))",
            "(0)(1^{3})",
            "(0)(1^(2){5})",
        ):
            with self.assertRaises(ValueError):
                pair.invert(gp.parse_bt(z))

    def test_one_step_insufficient(self):
        u, v = (1, 4, 12), (1, 5, 16)
        self.assertEqual(yr.rename(u, lambda d: d + int(d >= 2)), v)
        self.assertEqual([len(pair.predict(y)[-1]) for y in (u, v)], [3, 4])
        x = gp.parse_bt("(0)(1^(2,2)(2,1),1^(2,2),1^(2))")
        self.assertEqual(len(pair.invert(x)), 3)
        self.assertEqual(len(pair.invert(gp.move_bt(x, lambda d: d + (d >= 2)))), 7)

    def test_symbolic_parent(self):
        b = gp.parse_bt("(0)(1^(2,2){7}(2,1^(10,10){3}))")
        f, x = rf.Family.from_bt(b)
        self.assertEqual(f.bt(x), b)
        self.assertIn("+x1", rf.symbolic_bt(f))
        self.assertEqual(f.match_y(f.y(x)), x)
        self.assertEqual(f.match_bt(b), x)
        self.assertIsNone(f.match_bt(()))
        self.assertIsNone(f.match_y((1,)))

    def test_binomial(self):
        b = gp.parse_bt("(0)(1^(2,2){7},1^(2,2){3})")
        f, x = rf.Family.from_bt(b)
        self.assertEqual(x, (0, 2))
        self.assertEqual(len(f.components), 3)
        self.assertEqual(
            f.y(x), (1, 9, 161, 5953, 5954, 2, 11, 172, 6125, 12074, 12236)
        )
        p = f.polynomial()
        self.assertEqual(len(p.terms), 28)
        self.assertEqual(p.degrees(), (0, 1, 3, 6, 6, 0, 1, 3, 6, 6, 6))
        for v in ((0, 0), (2, 3), (10**6, 10**20)):
            self.assertEqual(p(v), f.y(v))
            self.assertEqual(rf.Family.from_y(f.y(v)), (f, v))
        self.assertEqual(rf.Family.from_bt(f.bt((8, 0))), (f, (8, 0)))

    def test_sparse_vs_dense(self):
        for seed in ((), (1,), (1, 4, 12), (1, 5, 16), (1, 11, 153)):
            f, x = rf.Family.from_y(seed)
            p = f.polynomial()
            self.assertEqual(p, f.polynomial(dense=True))
            self.assertEqual(p(x), seed)
        big = lambda x: (
            1,
            x[0] + 1,
            2 + comb(x[1], 2) * x[4],
            1 + comb(x[2], 3) * comb(x[3], 2),
        )
        self.assertEqual(af.differences(4, 5, big), rf.sparse(4, 5, big))

    def test_shape_and_counts(self):
        t = gp.parse_bt("(0)(1^(2,2){7},1^(2,2){3})")
        u = af.Chart.build(t)
        self.assertEqual(len(u.families), 6)
        self.assertEqual(u.invert(t), pair.invert(t))
        self.assertEqual(
            rc.numbers(3), dict(length=3, by_rank=[1, 4, 6, 4, 1], types=16, marked=179)
        )

    def test_example_formula(self):
        cmd = compute("family-bt", example(23), polynomial=True, at="999998")
        self.assertEqual(cmd["terms"][0]["coefficients"], digits(2))
        self.assertEqual(
            cmd["terms"][1]["coefficients"],
            tuple(b - a for a, b in zip(digits(2), digits(3))),
        )
        self.assertEqual(cmd["at"]["bt"], example(10**6))
        self.assertEqual(compute("pair-y", cmd["at"]["y"])["bt"], cmd["at"]["bt"])

    def test_anchor(self):
        for i in (5, 8, 11, 300):
            self.assertEqual(
                anchor((4, 8, 9, i + 7)), ((1, 2, 4, 5, i + 3), (1, 2, i), (1, 2, i))
            )

    def test_window(self):
        for code in ("B1/Y0", "Y0/B1", "Y1/B0", "Y0/B1/Y0/B0"):
            p = win.branches(code)
            z = win.start(33)
            f, x = win.Window.build(z, p)
            actual = f.evaluate(x)
            self.assertEqual(actual, tuple(win.trace(z, p)))
            self.assertEqual(f.polynomial()(x), actual[-1].y)
        self.assertEqual(actual[-1].b, win.start(32))

    def test_least(self):
        for h in range(4):
            path = (("B", 0),) * h
            d, k, t = win.least(path)
            self.assertEqual(d, h + 1)
            self.assertEqual(k, (2,))
            self.assertEqual(t[-1].b, win.start(1))
        self.assertEqual(win.uniform(3), (8, 3))
        self.assertEqual(win.sharp(3), (5, 2))

    def test_window_example(self):
        ans = compute("orbit", "1000000/B1/Y0", polynomial=True)
        self.assertEqual(ans["parameters"], (999997,))
        self.assertEqual(
            [s["coefficients"][-1] for s in ans["terms"]],
            [1306, 1807, 1786, 1216, 540, 140, 16],
        )
        self.assertTrue(ans["roundtrip"])


if __name__ == "__main__":
    unittest.main()
