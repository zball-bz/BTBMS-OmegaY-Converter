"""前缀上的字母、额外截断、同根上确界和旧位回落。"""

from __future__ import annotations

import unittest
from math import comb

from convert import compute, pair
from experimental import active_frame as frame
from experimental import elevated
from experimental import enrich_closed as band
from experimental.enrich_rows import append, pack, unpack
from experimental.fan_drop import Drop
from experimental.fork_forest import Exit, Forest
from full import grades as gr
from full import raw_steps as steps
from full import refined as cuts
from full import weak_y as w
from low import native_bt as bt
from low.bridge import show_y


class Intervals(unittest.TestCase):
    def both(self, y, b):
        self.assertEqual(pair("y", y, roundtrip=True)[1], b)
        self.assertEqual(pair("bt", b, roundtrip=True)[0], y)

    def test_fixed_letters(self):
        for stage, tail in ((elevated, "(3,3,1)"), (frame, "(3,3,3,3)")):
            e = pack(((stage.Y1,), (stage.B1,)))
            self.assertEqual(e.b, bt.parse_bt("(0)(1^(2,1))(1,1,1)" + tail))
            for j in range(4):
                y = w.step(e.y, j)
                b = bt.bt_step(e.b, j)
                self.both(y, stage.get(False).value(y))
                self.both(stage.get(True).value(b), b)
            self.both(e.y, e.b)
            for prefix in ((1, 3, 5), (1, 4), (1, 4, 17), (1, 5, 34)):
                p = cuts.Pair(*pair("y", prefix)[:2])
                z = pack(append(unpack(p), stage.Y1, stage.B1))
                self.both(z.y, z.b)
                self.assertEqual(stage.translate(stage.Y1), stage.B1)
                self.assertEqual(stage.translate(stage.B1, True), stage.Y1)
        b = bt.parse_bt("(0)(1^(2,1))(1,1,1)(3,3,3,3)")
        s = e.y[:-1]
        for j in range(9):
            if j:
                s += (s[-1] + 1 + comb(j + 3, 2),)
            self.assertEqual(w.step(e.y, j), s)
            self.both(s, bt.bt_step(b, j))

    def test_combination(self):
        test = (1, 4, 17, 60)
        small = cuts.Landmarks().coarse(False, test)
        wide = cuts.solve(False, test)
        self.assertLessEqual(small.lower.y, wide.lower.y)
        self.assertLessEqual(wide.upper.b, small.upper.b)
        if not wide.exact:
            self.assertLess(small.lower.y, wide.lower.y)
            self.assertLess(wide.lower.y, test)
            self.assertLess(test, wide.upper.y)
        for p in (wide.lower, wide.upper):
            self.assertEqual(compute("cut-bt", bt.show_bt(p.b))["result"], show_y(p.y))
            self.assertEqual(compute("cut-y", show_y(p.y))["result"], bt.show_bt(p.b))
        with self.assertRaises(ValueError):
            compute("cut-y", "1,2,17")
        with self.assertRaises(ValueError):
            compute("cut-bt", "(0)(1^(2,2)(3))")
        self.assertEqual(compute("cut-y", "∅")["result"], "∅")
        m = band.advance(band.ZERO)
        self.assertEqual(band.vicinity(m.b, True).lower, m)
        self.assertEqual(band.vicinity(m.y).lower, m)

    def test_exit(self):
        for s in ("0/0,0", "1/1,1,1/0,0", "2/2,2,1,2/0,0,1@3,2"):
            v = Exit(Forest.parse(s))
            self.both(v.y(), v.bt())
            self.assertEqual(compute("fork-forest", v.label())["y"], show_y(v.y()))
            for i in range(3):
                t = v.repeat(i)
                self.assertEqual(steps.step(v.table(), i), t.table())
                self.assertEqual(gr.step(v.form(), i), t.form())
        with self.assertRaises(ValueError):
            Exit(Forest.parse("0/0,0/0,0"))

    def test_return(self):
        q = Drop.parse("1/0,1/0,0=1")
        self.assertEqual(q.y(), (1, 4, 12, 19))
        self.both(q.y(), q.bt())
        self.assertEqual(compute("fan-return", q.label())["bt"], bt.show_bt(q.bt()))


if __name__ == "__main__":
    unittest.main()
