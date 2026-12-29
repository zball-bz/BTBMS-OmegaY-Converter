"""按原支、两侧位移与高位闭式独立核对倍增族。"""

import unittest
from unittest.mock import patch

from convert import compute
from experimental import graded_bell as bell
from experimental import graded_bell_seams as seams
from experimental import graded_bell_zero as zero
from experimental import graded_letters as g
from experimental import graded_scope_later as later
from experimental.bell_family import Point
from full import weak_y as wy
from low.native_bt import bt_step, parse_bt, show_bt
from low.plain_y import parse_y, show_y


class BellTests(unittest.TestCase):
    def test_difference_at_zero_and_one(self):
        y = (1, 4, 5, 2, 6, 11, 4, 10, 17, 25, 29, 9, 25, 42, 60, 73, 106, 139, 153)
        b = parse_bt("(0)(1^(2,2)(2,1),1^(2,2),1)(2,2)(3,3)(4,1^(5,5))")
        p = Point((2,), "bt", 0)
        self.assertEqual(p.y(), y)
        self.assertEqual(p.bt(), b)
        self.assertEqual(g.predict(y), b)
        self.assertEqual(g.invert(b), y)
        self.assertEqual(compute("bell-y", show_y(y))["bt"], show_bt(b))
        self.assertEqual(compute("bell-bt", show_bt(b))["y"], show_y(y))
        self.assertEqual(Point.from_y(y), p)
        self.assertEqual(Point.from_bt(b), p)
        self.assertEqual(Point((1,), "bt").y()[-1], 24)
        self.assertEqual(Point((1, 1), "bt").y()[16::8], (42, 41))

    def test_direct_seam(self):
        for ns in [(1,), (1, 1, 1), (3, 2), (4, 3, 1), (7, 2, 1)]:
            self.assertEqual(seams.direct(ns), zero.last_zero(ns))

    def test_true_branches(self):
        for ns in [(1,), (1, 1), (2, 1), (3, 2, 1)]:
            y, b = bell.pair(ns, "*", "*")
            self.assertEqual(g.predict(y), b)
            for i in (0, 1, 2):
                p, q = Point(ns, "y", i), Point(ns, "bt", i)
                self.assertEqual(wy.step(y, i), p.y())
                self.assertEqual(bt_step(b, i), q.bt())
                self.assertLess(q.y(), p.y())
                self.assertLess(q.bt(), p.bt())
                self.assertLess(p.bt(), bt_step(b, i + 1))
                for pt in [p, q]:
                    self.assertEqual(Point.from_y(pt.y()), pt)
                    self.assertEqual(Point.from_bt(pt.bt()), pt)
                    self.assertEqual(g.predict(pt.y()), pt.bt())
                    self.assertEqual(g.invert(pt.bt()), pt.y())

    def test_recognition_with_real_parameters(self):
        ns = (3, 2, 1, 1)
        for label in ["base", "top", "y/1", "bt/2"]:
            p = Point.parse("3,2,1,1/" + label)
            b = p.bt()
            self.assertEqual(p, Point.from_bt(b))
            self.assertEqual(p, Point.from_y(p.y()))
            self.assertEqual(p, Point.parse(p.descriptor()))
            self.assertEqual(p.levels, ns)
            for j in range(len(b) // 5):
                self.assertEqual(b[j * 5 : j * 5 + 5], p.block(j))

    def test_negative_examples(self):
        p = Point((2, 1), "bt", 1)
        for y in [(), (1,), p.y()[:-1], p.y()[:-1] + (0,), p.y()[:-1] + (3,)]:
            with self.assertRaises(ValueError):
                Point.from_y(y)
        t = p.bt()
        for b in [
            (),
            ((),),
            t[:-1],
            t[:2] + ((),) + t[3:],
            t[:3] + t[4:5] + t[3:4] + t[5:],
        ]:
            with self.assertRaises(ValueError):
                Point.from_bt(b)
        for label in ["1,2", "3,1/y", "1/bt/-1", "1/top/0", "3/unknown", "0"]:
            with self.assertRaises(ValueError):
                Point.parse(label)

    def test_compressed_without_expansion(self):
        p = Point((1,) * 128, "bt", 2)
        self.assertEqual(len(p.y()), 2575)
        self.assertEqual(p.columns, 5 << 127)
        with patch.object(
            Point, "bt", side_effect=AssertionError("unexpected expansion")
        ):
            x = compute("bell-y", show_y(p.y()), compact=True)
            self.assertEqual(x["bt"], p.descriptor())
            self.assertEqual(compute("bell-bt", x["bt"])["y"], x["y"])
            self.assertEqual(
                [len(c) for c in p.block(2**126 - 1)], [127, 129, 2, 2, 129]
            )

    def test_degree_polynomial(self):
        p = Point((10**140, 10**90, 100000, 7000, 7, 5, 2, 1))
        self.assertEqual(Point.from_y(p.y()), p)
        printed = show_y(p.y())
        self.assertGreater(max(map(len, printed.split(","))), 4300)
        self.assertEqual(parse_y(printed), p.y())
        self.assertEqual(compute("bell-y", printed, compact=True)["bt"], p.descriptor())

    def test_delayed_active_root(self):
        self.assertEqual(later.test(1, 1), (4, 9, 22, 55, 88, 102, 33, 22, 35, 39, 35))
        later.test(3, 2)
