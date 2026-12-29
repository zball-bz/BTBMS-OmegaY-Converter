"""Run with python3 -m unittest -v from this directory."""

from __future__ import annotations

import random
import unittest
from itertools import product

if __package__:
    from . import bridge as b
else:
    import bridge as b


class TestBridge(unittest.TestCase):
    def check_pair(self, y, t):
        self.assertTrue(b.is_standard_y(y))
        self.assertTrue(b.is_standard_bt(t))
        self.assertEqual(b.to_BT(y), t)
        self.assertEqual(b.from_BT(t), y)
        self.assertEqual(b.parse_bt(b.show_bt(t)), t)
        self.assertEqual(b.parse_y(b.show_y(y)), y)

    def test_anchors(self):
        examples = [
            ("∅", "∅"),
            ("1", "(0)"),
            ("1,1,1", "(0)(0)(0)"),
            ("1,2", "(0)(1)"),
            ("1,2,4", "(0)(1,1)"),
            ("1,3", "(0)(1^(2))"),
            ("1,3,3", "(0)(1^(2))(1^(3))"),
            ("1,3,4", "(0)(1^(2))(2)"),
            ("1,3,4,2,5,6,5", "(0)(1^(2))(2)(1^(4))"),
            ("1,3,4,2,5,7,5", "(0)(1^(2))(2,1^(3))"),
            ("1,3,4,2,5,7,10,5", "(0)(1^(2))(2^(3))"),
            ("1,3,4,2,5,7,11", "(0)(1^(2),1)"),
            ("1,3,4,2,5,8", "(0)(1^(2)(2))"),
            ("1,3,4,2,5,8,9", "(0)(1^(2)(3))"),
            ("1,3,4,2,5,8,10", "(0)(1^(2,1))"),
            ("1,3,4,2,5,8,10,4", "(0)(1^(2,1))(1,1)"),
            ("1,3,4,2,5,8,10,4,9,14,16", "(0)(1^(2,1))(1,1)(3^(4,1))"),
            ("1,3,4,2,5,8,10,4,9,14,16,5", "(0)(1^(2,1))(1,1)(3^(4,1))(3)"),
            ("1,3,4,2,5,8,10,4,9,14,16,6", "(0)(1^(2,1))(1,1)(3^(4,1))(3,1)"),
        ]
        for y, t in examples:
            with self.subTest(y=y):
                self.check_pair(b.parse_y(y), b.parse_bt(t))

    def test_upper_brackets(self):
        self.check_pair(b.Y_MAX, b.BT_MAX)
        up9 = b.Y_V + (9,)
        top9 = b.BT_C + b.parse_bt("(3^(5))")
        self.check_pair(up9, top9)
        self.check_pair(b.y_step(up9, 0), b.BT_C)
        for n in range(1, 8):
            y = b.y_step(up9, n)
            t = b.to_BT(y)
            self.check_pair(y, t)
            self.assertLess(b.bt_step(top9, n + 1), t)
            self.assertLess(t, b.bt_step(top9, n + 2))
        for suffix, tail in [
            ((7,), "(3,3)"),
            ((8,), "(3,3,3)"),
            ((6, 9), "(3,1)(5,5)"),
            ((10,), "(4)"),
            ((11,), "(4,1)"),
            ((12,), "(4,3)"),
            ((13,), "(4,3,3)"),
            ((14,), "(3^(4,1)(4))"),
            ((15,), "(3^(4,1)(5))"),
            ((16,), "(3^(4,1)(5,1))"),
            ((20,), "(3^(4,1)(5,5,5))"),
        ]:
            y = b.Y_V + suffix
            t = (b.BT_C[:-1] if suffix[0] >= 14 else b.BT_C) + b.parse_bt(tail)
            self.check_pair(y, t)
            for n in range(5):
                self.check_pair(b.y_step(y, n), b.bt_step(t, n))
        # Equal ranks of endpoints alone do not imply this property.
        self.assertNotEqual(
            b.to_BT(b.y_step((1, 3), 1)), b.bt_step(b.parse_bt("(0)(1^(2))"), 1)
        )

    def test_inside_an_open_height(self):
        def pair(n, s):
            y = b.Y_V + (n,)
            t = b.BT_C[:-1] + b.parse_bt("(3^(4,1)" + s + ")")
            self.check_pair(y, t)
            return y, t

        y, t = pair(17, "(5,1)(6)")
        for n in range(5):
            self.check_pair(b.y_step(y, n + 1), b.bt_step(t, n))
        y, t = pair(18, "(5,1)(6,1)")
        for n in range(1, 5):
            f = b.to_BT(b.y_step(y, n))
            self.assertLess(b.bt_step(t, n - 1), f)
            self.assertLess(f, b.bt_step(t, n))
        for a, s in [(19, "(5,5)"), (21, "(5^(6))")]:
            y, t = pair(a, s)
            for n in range(1, 6):
                self.check_pair(b.y_step(y, n), b.bt_step(t, n + 1))
        for n in range(5):
            y = b.y_step(b.Y_Z, n)
            f = b.to_BT(y)
            self.check_pair(y, f)
            self.assertLess(b.bt_step(b.BT_D, n), f)
            self.assertLess(f, b.bt_step(b.BT_D, n + 1))

    def test_successive_heights(self):
        self.check_pair(b.Y_Z, b.BT_D)
        for a, tail in [(5, "(3)"), (6, "(3,1)"), (7, "(3,3)")]:
            y = b.Y_Z + (a,)
            t = b.BT_D + b.parse_bt(tail)
            self.check_pair(y, t)
            for n in range(5):
                self.check_pair(b.y_step(y, n), b.bt_step(t, n))
        self.check_pair(b.Y_Z + (4,), b.BT_D + b.parse_bt("(1,1)"))

    def test_strong_trees(self):
        anchors = [
            ((6,), "(3,1)"),
            ((6, 7), "(3,1)(5)"),
            ((6, 8), "(3,1)(5,1)"),
            ((6, 9), "(3,1)(5,5)"),
            ((6, 8, 10, 8), "(3,1)(5,1)(6,1)(5,1)"),
            ((6, 8, 10, 10), "(3,1)(5,1)(6,1)(6,1)"),
            ((6, 8, 10, 8, 10, 6), "(3,1)(5,1)(6,1)(5,1)(8,1)(3,1)"),
        ]
        for a, c in anchors:
            y = b.Y_V + a
            bt = b.BT_C + b.parse_bt(c)
            self.check_pair(y, bt)
            for n in range(4):
                self.check_pair(b.y_step(y, n), b.bt_step(bt, n))

    def test_repeated_arcs(self):
        for n in range(6):
            y = b.Y_OMEGA + (4, 9, 14, 16) * n
            t = b.BT_OMEGA
            for k in range(n):
                t += (((0, ()), (0, ())), ((2 + 2 * k, (((3 + 2 * k, ()), (0, ())),)),))
            self.check_pair(y, t)

    def test_invalid(self):
        for s in ("a", "2,3", "1,,3", "1,-1", "1,0", "1,2)"):
            with self.assertRaises(ValueError):
                b.parse_y(s)
        for s in ("1", "(0)(,2)", "(0)(1^)", "(0,1)", "(2,)"):
            with self.assertRaises(ValueError):
                b.parse_bt(s)
        for s in ((1, 1, 2), (1, 2, 5), (1, 4), b.Y_MAX + (1,)):
            with self.assertRaises(ValueError):
                b.to_BT(s)
        for s in ("(0)(0)(1)", "(0)(2)", "(0)(1^(2,2))"):
            with self.assertRaises(ValueError):
                b.from_BT(b.parse_bt(s))

    def test_small_words(self):
        for n in range(4):
            for u in product(range(1, 6), repeat=n):
                y = (1,) + u
                if b.is_standard_y(y):
                    self.check_pair(y, b.to_BT(y))

    def test_generated_samples(self):
        randomizer = random.Random(539)
        tests = set()
        for _ in range(18):
            y = b.Y_MAX
            t = b.BT_MAX
            for _ in range(6):
                w = b.y_step(y, randomizer.randrange(3))
                if len(w) > 20:
                    w = b.y_step(y, 0)
                y = w
                tests.add((y, b.to_BT(y)))
                s = b.bt_step(t, randomizer.randrange(3))
                if len(b.show_bt(s)) > 75:
                    s = b.bt_step(t, 0)
                t = s
                tests.add((b.from_BT(t), t))
        previous = None
        for y, t in sorted(tests):
            self.check_pair(y, t)
            if previous is not None:
                self.assertLess(previous, t)
            previous = t


if __name__ == "__main__":
    unittest.main()
