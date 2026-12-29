"""混合次数、两类附根列以及自返区中外片的实际往返。"""

from __future__ import annotations

import unittest
from collections import Counter

from convert import compute, pair
from experimental import mixed_roots_cover as mix
from experimental import mobile, outer, priced, star, wider
from experimental import root_diagonal_cover as diagonal
from experimental import root_stairs_cover as stairs
from experimental.enrich_rows import pack
from experimental.mixed_roots import Chart, Row
from experimental.root_diagonal import Tagged
from experimental.root_stairs import Stairs
from experimental.second_chain import regression
from experimental.second_diagonal import SecondDiagonal
from experimental.stack_fee_cover import make
from full import weak_y as w
from full.grades import format_compact
from full.normal_y import normalize
from full.second_intervals import locate
from low.bridge import show_y
from low.native_bt import bt_step, show_bt
from test_high import explicit


class Expanded(unittest.TestCase):
    def both(self, y, b):
        self.assertEqual(pair("y", y, roundtrip=True)[1], b)
        self.assertEqual(pair("bt", b, roundtrip=True)[0], y)

    def chart(self, a):
        b = a.convert(lambda y: pair("y", y)[1])
        self.assertEqual(a.y(), normalize(a.raw(), shortcuts=False))
        self.both(a.y(), b.bt())

    def test_mixed(self):
        for head in [
            Chart((Row(3), Row(2), Row(0))),
            Chart((Row(2, None, (1,)), Row(2, (1,)), Row(1), Row(0, (), (1,)))),
            Chart((Row(3, (1, 2, 2), (1,)), Row(1, (), (1, 2, 2)))),
        ]:
            self.chart(head)
            for k in (3, 4, 6):
                self.chart(Stairs(head, k))

    def test_stairs(self):
        self.chart(Stairs(Chart((Row(0), Row(0), Row(0, ()))), 4))
        for d in (0, 1, 2, 4):
            z = Stairs(Chart((Row(d),)), 5)
            self.assertEqual(Stairs.read(False, d, z.y()), z)
            self.assertEqual(z.level(3), (8, 17 + d, 26 + d, 31 + d))

    def test_charged(self):
        for t in (
            (Row(4), Row(3, (), (1,))),
            (Row(3, (1, 2, 2), (1,)), Row(3, (), (1, 2, 2))),
            (Row(3, ()),),
        ):
            for v in ((1, 0), (1, 1, 0), (3, 2, 1)):
                a = Tagged(Chart(t), v)
                self.chart(a)
                self.assertEqual(Tagged.read(False, a.d, a.y()), a)
        with self.assertRaises(ValueError):
            Tagged(Chart((Row(2),)), (3, 0))

    def test_branches(self):
        t = Chart((Row(3), Row(2), Row(1, (1, 2))))
        b = t.convert(lambda y: pair("y", y)[1])
        st = Counter()
        for q in (
            mix.start(t.rows, 1, 2, True),
            stairs.start(t.rows, 4, 2, True),
            diagonal.start(t, b, (1, 1, 0), 2, True),
        ):
            for n in (1, 0, 0, 1, 0, 0, 1, 0):
                q = q.step(n, st)
        self.assertEqual(st["steps"], 24)

    def test_second(self):
        for p in (
            SecondDiagonal(0, (0,)),
            SecondDiagonal(0, (1,)),
            SecondDiagonal(1, (1, 0), 1),
            SecondDiagonal(2, (2, 1, 1)),
            SecondDiagonal(2, (3,), 2),
        ):
            self.both(p.y(), p.bt())
            self.assertEqual(explicit(format_compact(p.compact())), show_bt(p.bt()))
            for s in (False, True):
                self.assertEqual(locate(s, p.d, p.at(s)), (p, None))
                self.assertEqual(SecondDiagonal.read(s, p.at(s)), p)
            self.assertEqual(
                explicit(compute("locate-y", show_y(p.y()), compact=True)["result"]),
                show_bt(p.bt()),
            )
            for n in (0, 1, 2):
                self.assertEqual(bt_step(p.bt(), n), p.run(n))
                self.assertEqual(normalize(p.raw(), shortcuts=False), p.y())

    def test_exposure(self):
        regression()
        t = make(0, 0, 1)
        for i in (0, 0, 0, 1, 0, 0, 0, 1, 1, 0, 0, 1, 0, 0, 1, 2, 1, 1, 0, 1):
            t, _ = t.move(i, check=True)
        self.assertEqual(t.y, (1, 2, 5, 13, 21, 19, 29, 41, 58, 75, 73, 92))

    def test_initial(self):
        for f in (mobile, star, wider, priced, outer):
            x = pack(((f.Y1,), (f.B1,)))
            self.both(x.y, x.b)
            for n in (1, 2, 3):
                b = bt_step(x.b, n)
                y = w.step(x.y, n)
                self.both(y, pair("y", y)[1])
                self.both(pair("bt", b)[0], b)
                if f is wider:
                    self.both(y, b)
                if f is priced:
                    self.both(y, bt_step(x.b, n + 1))
                if f is outer:
                    self.assertEqual(
                        y[14:],
                        tuple(a + 22 * i for i in range(n) for a in (30, 39, 48)),
                    )
                    self.assertLess(b, pair("y", y)[1])
                    self.assertLess(pair("y", y)[1], bt_step(x.b, n + 1))


if __name__ == "__main__":
    unittest.main()
