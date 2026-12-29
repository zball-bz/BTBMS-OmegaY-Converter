"""Finite checks, including native reachability and the seam identity."""

import random
import unittest

from full import embedding as m
from full import weak_y as wy
from low.bridge import BT_MAX, Y_MAX, Y_OMEGA, parse_bt, y_step
from low.native_bt import bt_step, show_bt


def sample(seed=721, trials=100, steps=7):
    rng = random.Random(seed)
    words = {(), (1,), Y_MAX, Y_OMEGA, (1, 3, 8), (1, 3, 9), (1, 3, 10)}
    for _ in range(trials):
        y = (1, rng.randrange(2, 9))
        for i in range(steps):
            words.add(y)
            if len(y) < 2:
                break
            y = wy.step(y, rng.choice([0, 1, 2, 2, 3]))[:10]
            if len(y) > 1 and rng.randrange(3) == 0:
                y = y[:-1] + (rng.randint(1, y[-1]),)
    return sorted(words)


class FullTests(unittest.TestCase):
    def test_definitions(self):
        self.assertTrue(wy.standard((1, 3, 10)))
        self.assertTrue(wy.standard((1, 4, 9, 16)))
        self.assertFalse(wy.standard((1, 1, 2)))
        self.assertFalse(wy.standard((1, 3, 4, 9)))
        self.assertFalse(wy.standard((0,)))
        self.assertEqual(wy.step((1, 3, 8), 3), (1, 3, 7, 15, 31))
        self.assertEqual(wy.step((1, 3, 4, 2, 5, 8, 10), 3), y_step(Y_OMEGA, 3))
        self.assertEqual(wy.step(Y_MAX, 2), y_step(Y_MAX, 2))
        self.assertEqual(wy.decode(wy.encode((1, 10**30))), (1, 10**30))
        self.assertEqual(wy.step((1, 10**30), 1), (1, 10**30 - 1))
        self.assertEqual(m.embed((1, 2)), parse_bt("(0)(1^(2,1))"))
        self.assertEqual(m.left((1, 2)), parse_bt("(0)(1)"))
        self.assertEqual(m.inverse(parse_bt("(0)(1)")), None)
        self.assertEqual(m.ceiling(parse_bt("(0)(1)")), (1, 2))
        self.assertTrue(m.bt_standard(BT_MAX))
        self.assertFalse(m.bt_standard(m.LIMIT))

    def test_seams(self):
        prev = None
        for y in sample():
            val = m.embed(y)
            self.assertEqual(wy.decode(wy.encode(y)), y)
            if prev is not None:
                self.assertLess(prev, val)
            prev = val
            if not y or y[-1] == 1:
                continue
            d = m.dimension(y)
            for n in (0, 1, 2, 3):
                z = wy.step(y, n)
                self.assertLess(z, y)
                for k in {d, d + 1}:
                    lhs = bt_step(m.cap(y, k), n)
                    rhs = m.fixed(z, k)
                    self.assertEqual(lhs, rhs, (y, n, k))
                self.assertEqual(bt_step(m.left(y), n), m.embed(z), (y, n))
            self.assertLess(m.left(y), val)

    def test_standard_image(self):
        for y in [(1, 2), (1, 3), (1, 4), (1, 4, 6), Y_OMEGA, (1, 3, 8, 20)]:
            b, g = m.embed(y), m.left(y)
            self.assertTrue(m.bt_standard(b), show_bt(b))
            self.assertTrue(m.bt_standard(g), show_bt(g))
            self.assertEqual(m.inverse(b, check=False), y)
            self.assertEqual(m.ceiling(g, check=False), y)
            self.assertIsNone(m.inverse(g, check=False))

    def test_ceiling(self):
        for y in sample(421, 35, 5):
            b = m.embed(y)
            self.assertEqual(m.inverse(b, check=False), y)
            if not y or y[-1] == 1:
                continue
            self.assertEqual(m.ceiling(m.left(y), check=False), y)
            f = bt_step(b, 1)
            t = m.ceiling(f, check=False)
            self.assertLessEqual(t, y)
            self.assertLessEqual(f, m.embed(t))
            if t:
                if t[-1] == 1:
                    self.assertLess(m.left(t), f)
                else:
                    self.assertLessEqual(m.left(t), f)


if __name__ == "__main__":
    unittest.main()
