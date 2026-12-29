"""多枚独立外名、跨父与内根上的弱区。"""

from __future__ import annotations

import unittest
from collections import Counter

from convert import compute, pair
from experimental import deep_heads as h
from experimental import mobile
from experimental import root_material as m
from experimental import root_material_cover as mc
from experimental import root_powers as p
from experimental.root_material_checks import onset
from experimental.root_packets import Packet
from experimental.root_packets_checks import phys
from experimental.root_packets_cover import start
from experimental.root_packets_ports import Frame
from experimental.root_power_profile import gr
from full import packet_intervals as pi
from full import weak_y as w
from full.normal_y import normalize
from low.bridge import show_y
from low.native_bt import bt_step, show_bt
from test_high import explicit


class External(unittest.TestCase):
    def both(self, y, b):
        self.assertEqual(pair("bt", b, roundtrip=True)[0], y)
        self.assertEqual(pair("y", y, roundtrip=True)[1], b)

    def test_rows(self):
        for d in (0, 1, 2):
            st = Counter()
            for m1 in (1, 2, 4):
                onset(d, m1, 3, st)
                for s in (0, 1, 3):
                    q = Packet(d, m1, s)
                    self.both(q.y(), q.bt())
                    self.assertEqual(
                        compute("packets", q.label())["bt"], show_bt(q.bt())
                    )
                    self.assertEqual(
                        explicit(compute("packets", q.label(), compact=True)["bt"]),
                        show_bt(q.bt()),
                    )
                    for i in (1, 2):
                        phys(gr.step(q.form(), i), q, i, st)
                r = Frame.start(q).check(st).insert().check(st)
                r.visit().check(st).recover(3, st)
                a = start(Packet(d, m1, 1), 1)
                for k in (1, 0, 1, 0):
                    a = a.step(k, check=False)
            self.assertGreater(st["positions"], 0)
            for q in (Packet(d, 1, 0, True), Packet(d, 2, 1, True)):
                self.both(q.y(), q.bt())
                for i in range(3):
                    self.assertEqual(bt_step(q.bt(), i), q.repetition(i).bt())
            with self.assertRaises(ValueError):
                Packet(d, 2, 2, True)

    def test_shelves(self):
        for d in range(3):
            q = m.Shelf(d, 2)
            y = Packet(d).y()
            b = Packet(d).bt()
            for i in range(3):
                y = q.build(False, y)
                b = q.build(True, b)
                self.both(y, b)
            u = mc.start(q, (1, 2, 1), 1)
            for k in (1, 1, 0, 1):
                u = u.step(k, Counter())
            with self.assertRaises(ValueError):
                q.build(True, q.upper(True))

    def test_powers(self):
        for d in range(3):
            self.both(p.limit(False, d), p.limit(True, d))
            for W, last in (
                (((1, 1), (1,), ()), None),
                (((1, 3), (1, 1)), (1,)),
                (((1, 2),), 3),
            ):
                V = tuple(pair("y", z)[1] for z in W)
                a = p.build(False, d, W, last)
                b = p.build(
                    True, d, V, pair("y", last)[1] if isinstance(last, tuple) else last
                )
                self.both(a, b)
                y = pi.locate(False, d, a, search=False)
                z = pi.locate(True, d, b, search=False)
                self.both(y[0], z[0])
                self.assertEqual(y[1], z[1])
                if last == (1,):
                    self.assertTrue(y[-1][1] and z[-1][1])
                    self.both(y[-1][0], z[-1][0])

    def test_deep(self):
        W = ((1, 3), (1, 2), (1, 2), ())
        V = tuple(pair("y", z)[1] for z in W)
        for d in (0, 1, 4):
            self.both(h.root(False, d), h.root(True, d))
            self.assertEqual(h.root(False, d), normalize(h.root_raw(d)))
            self.assertEqual(
                explicit(
                    compute("locate-y", show_y(h.root(False, d)), compact=True)[
                        "result"
                    ]
                ),
                show_bt(h.root(True, d)),
            )
            for u in ((), (1,), (1, 2), Packet(d).y()):
                x = pair("y", u)[1]
                y = h.build(False, d, W, u)
                b = h.build(True, d, V, x)
                self.both(y, b)
                self.assertEqual(h.floor(False, d, y), (W[0], False))
                self.assertEqual(h.floor(True, d, b), (V[0], False))

    def test_mobile(self):
        from experimental.enrich_rows import pack

        x = pack(((mobile.Y1,), (mobile.B1,)))
        self.both(x.y, x.b)
        for i in range(1, 10):
            y = w.step(x.y, i)
            b = bt_step(x.b, i + 2)
            self.assertEqual(y[-i:], tuple(2**k for k in range(4, i + 4)))
            self.both(y, b)


if __name__ == "__main__":
    unittest.main()
