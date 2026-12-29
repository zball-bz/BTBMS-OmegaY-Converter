"""主稿关键的单侧判据、反例和跨层恢复。"""

from __future__ import annotations

import unittest

from convert import compute
from experimental import branch_chain as bc
from experimental import grade_pair as pair
from experimental import graded_letters as g
from experimental import graded_record_write as rw
from experimental import outer_alternative as alt
from experimental import outer_y_reverse as anchor
from experimental.graded_transfer_seams import source
from experimental.physical_first_audit import transfer_case
from full import strong as st
from full import weak_y as w
from low.native_bt import show_bt
from low.plain_y import show_y


class Audit(unittest.TestCase):
    def test_weak_section_bounds(self):
        for n in (5, 7, 88, 361, 10**8):
            d = (4, 8, 9, n + 7)
            weak = (1, 2, n)
            u, peak, actual = anchor.material(d)
            self.assertEqual(u, (1, 2, 4, 5, n + 3))
            self.assertFalse(st.standard(u))
            self.assertEqual((peak, actual), (weak, weak))
            self.assertEqual(alt.least(d), weak)
            self.assertEqual(st.least(d), weak)

    def test_direct_reader(self):
        y = (1, 3, 4, 2, 5, 8, 10)
        self.assertEqual(alt.direct.strong(y), (1, 2, 5, 8, 10))
        for t in (y, (1, 3, 1, 2, 4), (1, 2, 4, 5, 8, 9), (1, 8, 114, 2840)):
            if not w.standard(t):
                continue
            b = g.predict(t)
            a = alt.Outer(False).value(t)
            self.assertEqual(a, b)
            self.assertEqual(alt.Outer(True, records=True).value(a), t)

    def test_explicit_counter(self):
        transfer_case()
        h = (4, 12, 45, 77)
        self.assertEqual(rw.write(g.yread(h)), h)

    def test_hidden_old_and_new(self):
        h = (4, 10, 36, 63, 91, 115, 36, 61, 65, 74, 84, 95, 103, 74, 36, 37)
        forest = g.yread(h)
        self.assertEqual(g.ywrite(forest), h)
        self.assertEqual(rw.write(forest), h)
        self.assertEqual(
            tuple(rw.record_write(forest)), rw.ry.encode((1, 2) + h, check=False)
        )
        for n in (1, 2, 3, 5):
            u = source(n)
            self.assertEqual(rw.write(g.yread(u)), u)

    def test_real_terms(self):
        for d in range(4):
            for k in (0, 1):
                f = bc.Chain.path(d, *((k,) * d))
                u = f.y()
                b = g.predict(u)
                z = compute("general", show_y(u), audit=True)
                q = compute("general-bt", show_bt(b), audit=True)
                self.assertTrue(z["roundtrip"] and q["roundtrip"])
                self.assertEqual(z["checks"], q["checks"])
                self.assertEqual(
                    z["checks"]["records"], sorted(pair.levels(rw.ry.encode(u)))
                )
                self.assertEqual(q["y"], show_y(u))

    def test_cli(self):
        for y in ("∅", "1", "1,2", "1,5,24", "1,7,8,2,9,15,67,715,3563"):
            t = compute("general", y, compact=True, audit=True)
            self.assertTrue(t["roundtrip"])
            self.assertEqual("matched", t["checks"]["outer_bt"])
            self.assertEqual(t["proof_status"], "draft")
        with self.assertRaises(ValueError):
            compute("general-bt", "(0)(1^(2,2)(3))", audit=True)
        with self.assertRaises(ValueError):
            compute("general", "1,2,5", audit=True)


if __name__ == "__main__":
    unittest.main()
