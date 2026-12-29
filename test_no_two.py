"""不经全域换算器的三类附高特例和交叉检查。"""

from __future__ import annotations

from collections import Counter
from unittest import TestCase
from unittest.mock import patch

from convert import compute
from experimental import flat_shift as f
from experimental import graded_letters as g
from experimental import graded_static as ph
from experimental import high_slice as h
from experimental import high_slice_checks as checks
from experimental import naked_reverse as r
from low.native_bt import parse_bt, show_bt


class NoTwoTests(TestCase):
    def test_short(self):
        y = (1, 3, 4, 7, 9, 7)
        b = parse_bt("(0)(1^(2,1),1)(2^(3,1))(3^(4,3),3)(4^(5,1),3^(5))")
        with (
            patch.object(g, "get", side_effect=AssertionError("used full converter")),
            patch.object(ph, "upper", side_effect=AssertionError("used nested shifts")),
        ):
            self.assertEqual(h.no_two(y), b)
            st = Counter()
            self.assertEqual(r.invert(b, stats=st), y)
            self.assertEqual(st["borrow"], 1)
            self.assertEqual(compute("no2-bt", show_bt(b))["y"], "1,3,4,7,9,7")
            self.assertEqual(compute("no2", "1,3,4,7,9,7")["bt"], show_bt(b))

    def test_empty_and_rejected(self):
        for y in [(), (1,), (1, 1), (1, 4, 6, 7, 8, 1, 3, 1, 1)]:
            self.assertEqual(r.invert(h.no_two(y)), y)
        with self.assertRaises(ValueError):
            h.no_two((1, 4, 2))
        for term in ("(0)(1,1)", "(0)(1)", "(0)(1^(2,2)(2,1^(4,4)))"):
            with self.assertRaises(ValueError):
                r.invert(parse_bt(term))

    def test_flat(self):
        for y in [
            (1, 3, 8),
            (1, 3, 8, 9),
            (1, 4, 5, 3, 5),
            (1, 4, 5, 3, 11, 35, 3, 11, 35),
            (1, 4, 15, 52),
            (1, 6, 56, 839, 19896, 19897, 13348, 206441, 3193626, 7),
        ]:
            b = h.no_two(y)
            self.assertEqual(g.predict(y), b)
            self.assertEqual(r.invert(b), y)
            u = f.apply(f.compress(b))
            self.assertEqual(f.expand(u), ph.upper(b))
            self.assertEqual(f.apply(u, True), f.compress(b))

    def test_small_views(self):
        self.assertEqual(checks.test("enum", 3, 3, 10)["terms"], 392)
        self.assertGreater(checks.test("all", 4, 9, 18, 391, 2)["top"], 0)
        self.assertGreater(checks.test("lift", 5, 9, 14, 197, 2)["total"], 0)
