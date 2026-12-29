"""标记的两侧判据、逐槽共轭、非对称真支和共同分界。"""

import unittest
from collections import Counter

from convert import compute
from experimental import branch_window as win
from experimental import bt_conjugate as bc
from experimental import grade_gap as gp
from experimental import grade_gap_colours as colours
from experimental import grade_gap_marks as marks
from experimental import grade_gap_paths as paths
from experimental import grade_minimal as atlas
from experimental import grade_pair as pair
from experimental import graded_letters as g
from experimental import physical_branch_counter as counter
from full import grade_order_y as rec
from full import grades as gr
from low.native_bt import bt_step


class GradeActions(unittest.TestCase):
    def test_first_three(self):
        for y in [
            (),
            (1,),
            (1, 5, 24),
            (1, 3, 1, 3),
            (1, 5, 16),
            (1, 11, 153),
            (1, 4, 5, 2, 6, 9, 17, 13, 5, 16, 26, 61, 54, 82, 93),
        ]:
            b = pair.predict(y)
            f, x = atlas.Minimal.from_y(y)
            self.assertEqual(atlas.Minimal.from_bt(b), (f, x))
            self.assertEqual(f.y(x), y)
            self.assertEqual(f.bt(x), b)
            self.assertEqual(f.match_y(y), x)
            self.assertEqual(f.match_bt(b), x)
            self.assertEqual(f.R | f.S, set(range(1 + max(f.R | f.S))))
            self.assertEqual(set(marks.blocked(y)), set(paths.blocked_code(b)))
            self.assertEqual(colours.compressed(b).records, pair.levels(rec.encode(y)))
            z = (10**4,) * len(x)
            self.assertEqual(pair.predict(f.y(z)), f.bt(z))

    def test_discrete(self):
        v = compute("family-y", "1,5,24", minimal=True, polynomial=True, at="5")
        self.assertEqual(v["forbidden"], (3,))
        self.assertEqual(v["seed_y"], "1,5,24")
        self.assertEqual(v["minimum_representatives"], 2)
        self.assertEqual([a["coefficients"][-1] for a in v["terms"]], [24, 18, 7, 1])
        self.assertEqual(v["at"]["y"], "1,10,194")

    def test_actions(self):
        y = (1, 5, 24)
        b = g.predict(y)
        c = Counter()
        z = bc.apply(b, [(3, 1)], stats=c)
        self.assertEqual(c["insert"], 1)
        self.assertEqual(c["replace"], 1)
        self.assertEqual(g.invert(z), rec.rename(y, lambda k: k + (k >= 3)))
        self.assertNotEqual(
            gr.encode(z), gp.move_bt(gr.encode(b), lambda k: k + (k >= 3))
        )
        self.assertEqual(bc.action(gr.encode(b), [(3, 1)]), gr.encode(z))

    def test_composition(self):
        for y in ((1, 5, 16), (1, 5, 24), (1, 8, 114, 2840)):
            a = pair.predict(y)
            c = bc.action(bc.action(a, [(3, 4)]), [(2, 7), (8, 3)])
            expect = bc.action(a, [(2, 7), (3, 4), (4, 3)])
            self.assertEqual(c, expect)
            f = lambda t: t + 7 * (t >= 2) + 4 * (t >= 3) + 3 * (t >= 4)
            self.assertEqual(pair.invert(c), rec.rename(y, f))

    def test_prototype(self):
        p = bc.Prototype((1, 11, 153))
        self.assertEqual(p.y(p.parameters), (1, 11, 153))
        for x in [(0, 0, 0, 0), (1, 2, 3, 4), (10**60, 0, 10**37, 354)]:
            self.assertEqual(p.bt(x), pair.predict(p.y(x)))

    def test_unaligned_support(self):
        b = gr.decode(counter.matrix())
        self.assertEqual(g.invert(b), counter.Y)
        for i, y in enumerate(counter.Z):
            t = bt_step(b, i)
            self.assertEqual(g.invert(t), y)
            self.assertEqual(g.predict(y), t)
            self.assertEqual(counter.strict(counter.Y)[0], {0, 1, 4, 5})
            self.assertEqual(counter.strict(y)[0], {0, 1, 2, 4, 5})
            self.assertEqual(set(gp.active(gr.encode(t))) - {0}, {1, 4, 5})

    def test_base_shift(self):
        for route in ("Y1/B1/Y0", "B0/B0/B0", "B1/Y1/B0", "Y0/B0/B0"):
            q = win.branches(route)
            b = win.start(10)
            small, x = win.Window.build(b, q)
            wide, z = win.Window.build(b, q, direct=False)
            self.assertEqual(small.evaluate(x), wide.evaluate(z))
            self.assertEqual(small.width, 5)
            self.assertEqual(x, (6,))


if __name__ == "__main__":
    unittest.main()
