"""随包的可复核表和复制目标。"""

import unittest
from collections import Counter

from experimental import grade_pair as pair
from experimental import phy_trap_y as trap
from experimental import physical_cut_cases as nested
from experimental import physical_cut_history as moving
from experimental import record_edges as edges
from experimental import record_short as short
from experimental.branch_chain_checks import long
from experimental.graded_letters import B_TOP
from full import grades as gr
from low.native_bt import bt_step


class Snapshot(unittest.TestCase):
    def test_short(self):
        t = short.Table()
        for y in (
            (),
            (1,),
            (1, 1),
            (1, 2),
            (1, 5, 24),
            (1, 6, 7, 4),
            (1, 19, 1328, 106620),
            (1, 1000002, 2000004, 2000004),
        ):
            b = t.predict(y)
            self.assertEqual(t.invert(b), y)
            self.assertEqual(pair.predict(y), b)
        with self.assertRaises(ValueError):
            t.invert(gr.encode(bt_step(B_TOP, 0)))

    def test_extra_edge(self):
        t = short.Table()
        st = Counter()
        edges.check((1, 5, 6, 3), t, 4, st)
        self.assertEqual(st["extra edges"], 1)
        self.assertEqual(st["extra adjacent"], 1)

    def test_nested(self):
        self.assertEqual(nested.check()[:3], ((2, 0, 1), (1, 0, 1), 9))
        self.assertEqual(nested.check(3, 2)[2], 11)

    def test_raw(self):
        st = moving.raw(4)
        self.assertGreater(st["tables"], 0)
        self.assertEqual(st["ordinary"] + st["relative only"], st["tables"])

    def test_equal(self):
        u, v = trap.boundary(2, 0)
        self.assertEqual((u[58], v[58]), (21819, 21823))

    def test_long(self):
        self.assertEqual(long(3)["length"], 65)


if __name__ == "__main__":
    unittest.main()
