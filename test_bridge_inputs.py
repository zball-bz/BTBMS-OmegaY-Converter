"""双向装配的必要条件，尤其是能够读回而应被拒绝的表。"""

from collections import Counter
from unittest import TestCase

from experimental import (
    bridge_audit,
    bridge_relative,
    graded_scope,
    graded_weak_runs,
    physical_image,
    physical_low_image,
)
from experimental import graded_letters as g
from experimental import graded_repeated_return as repeated
from experimental import graded_static as ph
from experimental.graded_ledger import Invalid
from low.native_bt import parse_bt


class BridgeEntryTests(TestCase):
    def test_real_source_not_just_fingerprint(self):
        st = Counter()
        raw = bridge_audit.run_one((4, 9, 8, 17, 12, 20, 8, 16), st, 2)
        self.assertEqual(st["edge_reject"], 2)
        self.assertGreater(st["first_gate"], 0)
        self.assertEqual(
            g.invert(g._decode(raw)), (1, 3, 2, 5, 4, 9, 8, 17, 12, 20, 8, 16)
        )

    def test_two_low_exits_still_needed(self):
        U = parse_bt("(0)(1,1,1)(2,1)(3^(4,4)(4))")
        t = physical_image.relative(U)
        self.assertFalse(physical_image.supports(t))
        self.assertEqual(ph.upper(t), U)
        out = {}
        st = Counter()
        bridge_relative.enter(U, st, out, False)
        self.assertEqual(tuple(out.values()), ((4, 8, 11, 18),))
        self.assertEqual(st["negative"], 1)
        with self.assertRaises(ValueError):
            physical_image.inverse(U)

    def test_old_root_and_inner_pair(self):
        for b in ("(0)(1^(2,1))(2^(3,2,2))", "(0)(1^(2,2))(2,1)(3,1)(4,4)"):
            with self.assertRaises(physical_image.Outside):
                physical_image.relative(parse_bt(b))
        self.assertTrue(g.bt_standard(parse_bt("(0)(1^(2,2))(2,1)(3,1)(4)")))

    def test_passive_upper_bound(self):
        b = parse_bt("(0)(1,1,1)(2,2,2)(3,3)(4,4)(5,2,2,2)")
        t = g.bread(g._encode(b))
        w = tuple(g.get(True).tree(v, 0) for v in t)
        with self.assertRaisesRegex(Invalid, "hidden backbone"):
            graded_scope.Scope().apply(w)
        with self.assertRaises(physical_image.Outside):
            physical_image.relative(b)
        with self.assertRaises(ValueError):
            g.ywrite(w)

    def test_two_parameter_families(self):
        for e in range(4):
            graded_weak_runs.check(3, 4, e)
        for z in (
            repeated.Return(2, 2, 2, 2, 0, 2),
            repeated.Return(3, 1, 2, 0, -1, 3),
        ):
            b, y = z.bt(), z.y()
            self.assertEqual(repeated.from_y(y), z)
            self.assertEqual(repeated.from_bt(b), z)
            self.assertEqual(g.predict(y), b)
            self.assertEqual(g.invert(b), y)
            self.assertEqual(physical_low_image.inverse(ph.inflate(b)), b)

    def test_small_unguided(self):
        c = bridge_relative.audit(6, relabel=1)
        self.assertEqual((c["tested"], c["negative"], c["shifted"]), (400, 1, 28))
