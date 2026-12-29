"""统一候选、真实高位点和分支读法的回归。"""

from __future__ import annotations

import unittest
from experimental import graded_turn,graded_seal,graded_preledger,graded_tail,graded_static,graded_static_checks
from unittest.mock import patch
from collections import Counter

from convert import compute
from experimental import branch_letters as opened
from experimental import branching as tree
from experimental import domain_checks as tests
from experimental import (
    graded_hidden,
    graded_repeat,
    graded_round,
    graded_support,
    graded_switch,
)
from experimental import graded_letters as g
from experimental import graded_letters_caps as caps
from experimental import graded_letters_checks as checks
from experimental.graded_schedule import audit
from experimental.indexed_tip import Index
from experimental.terminal_path import Cut
from full import grades as gr
from full import weak_y as w
from full.calibrated import translate as confirmed
from full.return_rows import Relay
from full.template_y_weak_epsilon import Atom, cnf
from low.native_bt import parse_bt, show_bt


class GeneralTests(unittest.TestCase):
    def test_ends(self):
        for y in [
            (),
            (1,),
            (1, 1),
            (1, 2),
            (1, 2, 3),
            (1, 3),
            (1, 3, 8),
            (1, 4),
            (1, 5),
        ]:
            b = g.predict(y)
            self.assertEqual(g.invert(b), y)
            self.assertEqual(confirmed(False, y)[0], b)
        with self.assertRaises(ValueError):
            g.invert(g.B_TOP)
        with self.assertRaises(ValueError):
            g.predict((1, 2, 6))

    def test_examples(self):
        self.assertTrue(checks.examples())
        for y in [(1, 4, 6, 7, 8), (1, 3, 9, 25, 36, 24, 26)]:
            b = g.predict(y)
            self.assertTrue(compute("general-bt", show_bt(b))["roundtrip"])
            self.assertFalse(compute("general", ",".join(map(str, y)))["exact"])

    def test_natural_clone(self):
        self.assertEqual(tests.clash(6)["terms"], 7)
        t = parse_bt("(0)(1^(2,2))(2,2,2)(1^(4,1),1,1)(4^(5,1),4,1)")
        self.assertNotEqual(caps.inflate(t), caps.inflate(t[:-1]))
        self.assertEqual(g.invert(t), g.invert(t[:-1]) + (38,))

    def test_open_tail(self):
        h = (4, 10, 33, 31, 106, 181, 192)
        self.assertEqual(g.ywrite(g.yread(h)), h)
        y = (
            1,
            4,
            17,
            15,
            54,
            55,
            2,
            6,
            23,
            21,
            75,
            129,
            134,
            4,
            10,
            33,
            31,
            106,
            181,
            192,
        )
        b = parse_bt("(0)(1^(2,2)(2,1),1^(2,2)(2))(2^(3,3)(3,1),2^(3,3),2^(3,2,2))")
        self.assertEqual(g.predict(y), b)
        self.assertEqual(g.invert(b), y)

    def test_shadow(self):
        for y in (
            (1, 4, 5, 3, 5),
            (1, 4, 5, 3, 7),
            (1, 4, 5, 3, 11, 26),
            (1, 4, 5, 3, 11, 35, 4),
            (1, 3, 10, 28, 67, 67),
            (1, 4, 17, 26, 16),
            (1, 3, 9, 11, 3, 1, 3, 3),
        ):
            b = tree.translate(y)
            self.assertEqual(tree.translate(b, True), y)
            self.assertEqual(g.predict(y), b)

    def test_relative(self):
        for y in (
            (1, 3, 8, 18, 38),
            (1, 3, 8, 2, 5, 13, 4, 9, 22, 8, 17, 39),
            (1, 3, 9, 25, 36, 24, 26),
            (1, 4, 17, 77, 366, 1794, 8962),
        ):
            b = opened.translate(y)
            self.assertEqual(opened.translate(b, True), y)
            self.assertEqual(g.predict(y), b)
        with self.assertRaises(ValueError):
            tree.translate((1, 3, 4, 2, 5, 8))
        with self.assertRaises(ValueError):
            opened.translate((1, 3, 4, 2, 5, 8))

    def test_high_addresses(self):
        x = Index.label("0,4/0,3/0,3.1,2/0,3.1,2.2,1/0,3.1,2.2,0")
        y, b = x.terms()
        self.assertEqual(y, (1, 6, 41, 309, 2505, 21441, 21442))
        self.assertEqual(confirmed(False, y)[0], b)
        self.assertEqual(confirmed(True, b)[0], y)
        self.assertEqual(g.predict(y), b)
        self.assertEqual(cnf(y, "y"), Atom(y))
        for t in ((1, 4, 16, 66, 67), (1, 4, 16, 66, 128), (1, 4, 16, 66, 179)):
            x = Cut.read(False, t)
            self.assertIsNotNone(x)
            self.assertEqual(confirmed(False, t)[0], x.bt())
            self.assertEqual(g.predict(t), x.bt())

    def test_relay(self):
        for v in (
            Relay((2,), ((3, (0,)), (1, (1, 0)), (0, (1,))), 0),
            Relay((2,), ((2, (1, 0)), (1, (1,))), 0, 0),
        ):
            self.assertEqual(g.predict(v.y()), v.bt())
            self.assertEqual(g.invert(v.bt()), v.y())
            for n in (1, 2):
                y = w.step(v.y(), n)
                self.assertLess(g.predict(y), v.bt())
                self.assertEqual(gr.step(v.form(), n), v.branch(n))

    def test_adjacent_rounds(self):
        stats = graded_round.audit(1, 14, 266, 48)
        self.assertEqual(stats["pairs"], stats["terms"] - 1)
        self.assertEqual(stats["up"], stats["down"])
        self.assertGreater(stats["paired_rounds"], 0)
        self.assertGreater(stats["skip"], 0)

    def test_hidden_payment(self):
        self.assertEqual(len(graded_hidden.guard_example()), 8)
        st = graded_hidden.pair()
        for t, n, end in zip(st, (102, 81), (79837, 38665)):
            y = g.invert(t)
            self.assertEqual((len(y), y[-1]), (n, end))
            self.assertEqual(g.predict(y), t)
        self.assertLess(g.invert(st[0]), g.invert(st[1]))

    def test_early_fees_held_fixed(self):
        y0 = (
            1,
            5,
            6,
            2,
            7,
            10,
            12,
            4,
            11,
            16,
            19,
            15,
            22,
            10,
            37,
            62,
            69,
            61,
            172,
            279,
            300,
            374,
            275,
        )
        for i in (1, 2, 3):
            t = graded_repeat.repeated(i)
            y = y0 + (710, 1143, 2898, 9795) * i
            self.assertEqual(g.invert(t), y)
            self.assertEqual(g.predict(y), t)
        t = graded_repeat.repeated(3, True)
        self.assertEqual(g.invert(t), y0 + (710, 1143, 2898, 9795, 2896, 9757, 35915))
        self.assertEqual(g.predict(g.invert(t)), t)

    def test_recursive_labels(self):
        t, u, st = graded_support.example()
        self.assertGreater(st["shape_changed"], 0)
        self.assertGreater(st["calls"], 0)
        self.assertEqual(g.predict(g.invert(t)), t)
        self.assertEqual(caps.deflate(u), t)
        part = graded_switch.audit(5)
        self.assertEqual(
            (part["tested"], part["real"], part["threshold"]), (194, 136, 13)
        )

    def test_real_turn(self):
        self.assertEqual(graded_turn.verify(2,1,1),(1,4,17,18,2,6,23,39))
        self.assertEqual(graded_turn.verify(2,2,1),(1,4,17,77,78,2,6,23,100,174,179,4,10,33,133,230,237,229,638))
        self.assertEqual(graded_turn.audit(3,3,2)['not_turn'],12)

    def test_physical(self):
        terms=[graded_turn.term(),graded_repeat.repeated(2),*graded_hidden.pair()]
        st=Counter()
        for t in terms:
            with patch.object(caps,'read',side_effect=AssertionError("must not recover Y rows on the BT side")):
                u=graded_static.inflate(t)
                self.assertEqual(graded_static.deflate(u),t)
            graded_static_checks.run(t,st,wide=True)
        self.assertEqual(st['steps'],st['reverse'])
        self.assertGreater(st['steps'],0)
        self.assertGreater(st['different_top'],0)
        self.assertGreater(graded_seal.audit(1,27,375)['hit'],0)
        self.assertGreater(graded_preledger.audit(1,28,138)['inside'],0)
        self.assertGreater(graded_tail.audit("fixed",9,2,77,1)['star'],0)

    def test_private_price_paths(self):
        y = (1, 2, 4, 9, 22, 55, 136, 329, 522, 556, 592, 632, 645, 675, 738, 865,
             1122, 1379, 1507, 1122, 1379, 1507)
        views = (((2, 3, 12, 13, 14, 15), 6), (tuple(range(2, 16)), 14))
        for order in (views, views[::-1]):
            a = g.prepare(y)
            for path, m in order:
                self.assertEqual(g.price(y, a, 16, path), g.highest(m))
            self.assertEqual(g.ypacket(y, a, 3, len(y), 4, (2,)).kids, g.yread(y[2:]))

    def test_schedule(self):
        st = audit(1, 10, 1682, 45)
        self.assertGreater(st["all"], 0)
        self.assertGreater(st["opened"], 0)
        self.assertGreater(st["closed"], 0)


if __name__ == "__main__":
    unittest.main()
