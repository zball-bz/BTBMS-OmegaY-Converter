"""统一入口和扩大初段的反例回归。"""

import json
import unittest
from contextlib import redirect_stdout
from io import StringIO

from convert import compute, main
from evidence import vertical_caps
from experimental import (
    affine_caps,
    arm_guard_multi,
    cold_shared,
    nested,
    strict_alias,
    whole_guard,
)
from experimental import ladder as lp
from full import embedding, weak_y
from low import bridge as low


class InterfaceTests(unittest.TestCase):
    def test_normal(self):
        self.assertEqual(compute("y", "∅", roundtrip=True)["bt"], "∅")
        self.assertEqual(compute("bt", "(0)")["y"], "1")
        self.assertEqual(compute("bt", "(0)(1)")["y"], "1,2")
        self.assertEqual(compute("y", "[1,3,4]")["bt"], "(0)(1^(2))(2)")
        where = StringIO()
        with redirect_stdout(where):
            main(["y", "1,3,4,2,5,8,10", "--roundtrip", "--json"])
        row = json.loads(where.getvalue())
        self.assertTrue(row["roundtrip"])
        self.assertEqual(row["result"], "(0)(1^(2,1))")
        self.assertEqual(row["mode"], "paper")

    def test_reject(self):
        for op, value in [
            ("bt", "(0)(1^(2,2)(3))"),
            ("y", "1,1,2"),
            ("bt", "(0)(2)"),
            ("y", "1,3,0"),
            ("y", "1,3,4,9"),
        ]:
            with self.assertRaises(ValueError):
                compute(op, value, candidate=True)
        self.assertEqual(compute("y", "1,4,6,6",roundtrip=True)["bt"],
                        "(0)(1^(2,2)(2,1),1^(2,2),1)(2^(3,3)(3,1),1)(2^(4,4)(4,1),1)")
        with self.assertRaises(ValueError):
            compute("y", "1,4,6,7,8")
        self.assertEqual(compute("y","1,3,8,9",roundtrip=True)["bt"],low.show_bt(cold_shared.B_TOP))
        self.assertEqual(compute("y","1,3,8")["mode"], "calibrated")
        self.assertEqual(compute("y","1,4,1",candidate=True)["bt"],"(0)(1^(2,2)(2))(0)")

    def test_extended(self):
        out = compute("y", "1,3,8", candidate=True, roundtrip=True, through=4)
        self.assertEqual(out["mode"], "ladder")
        self.assertEqual(out["result"], "(0)(1^(2,1),1^(2))")
        self.assertEqual([z["least_cover"] for z in out["branches"]], [0, 2, 3, 4, 5])
        self.assertTrue(all(z["exact"] for z in out["branches"][1:]))
        out = compute("bt", low.show_bt(cold_shared.B_TOP), candidate=True, through=4)
        self.assertEqual(out["mode"], "shared")
        self.assertEqual(out["y"], "1,3,8,9")
        self.assertEqual([z["least_cover"] for z in out["branches"]], [0, 0, 1, 2, 3])

    def test_embedding_is_separate(self):
        self.assertEqual(compute("y", "1,2")["bt"], "(0)(1)")
        self.assertEqual(compute("embed", "1,2")["result"], "(0)(1^(2,1))")
        self.assertFalse(compute("ceiling", "(0)(1)")["in_image"])
        for s in ("1,4,6", "1,3,8,20", "1,2", "∅"):
            t = compute("embed", s)
            self.assertEqual(compute("ceiling", t["result"])["result"], s)
            self.assertTrue(compute("ceiling", t["result"])["in_image"])

    def test_disputed_order(self):
        y = low.Y_Z + (13, 22, 31, 36, 30)
        suffix = {39: "(3,3)", 43: "(3,3,3)", 45: "(3^(4,1),3)"}
        for k, z in suffix.items():
            v = compute("y", low.show_y(y + (k,)), candidate=True, roundtrip=True)
            self.assertEqual(v["bt"], "(0)(1^(2,1))(2^(3,2))" + z)


class ProjectionEdges(unittest.TestCase):
    def check_case(self, y):
        t = lp.predict(y, verify=True)
        self.assertEqual(lp.invert_digits(t), y)
        self.assertTrue(affine_caps.legal(t))
        self.assertLess(lp.predict(weak_y.step(y, 1)), t)
        return t

    def test_different_root(self):
        a = (1, 3, 6, 12, 13, 2, 5, 11, 23)
        images = [self.check_case(a + (v,)) for v in range(31, 36)]
        self.assertEqual(images, sorted(set(images)))

    def test_active_second_price(self):
        t = (1, 3, 4, 7, 8, 2, 5, 9, 16, 23, 28, 5)
        self.check_case(t)

    def test_keep_saturated_lender(self):
        t = (1, 3, 7, 2, 5, 11, 4, 9, 15, 13, 9, 14, 17, 14)
        v = self.check_case(t)
        z = self.check_case(t[:-1])
        self.assertEqual(v, z + low.parse_bt("(6^(10,6),6)"))
        for n in range(5):
            self.assertEqual(lp.predict(weak_y.step(t, n)), low.bt_step(v, n))

    def test_hidden_ladder(self):
        t = (1, 3, 7, 15, 31, 2, 5, 12, 9, 16, 23, 26, 33)
        v = self.check_case(t)
        self.assertEqual(len(v[-1][-1][1]), 1)
        for n in (1, 2, 4):
            z = strict_alias.certify(t, n)
            self.assertLess(low.bt_step(v, n), z.lower)
            self.assertLess(z.lower, low.bt_step(v, n + 1))
        self.assertEqual(nested.inspect(t).kind, "exterior")

    def test_forecast_before_normalization(self):
        t = (1, 3, 6, 12, 13, 2, 5, 11, 23, 35, 41, 53)
        raw = lp.Projection(t).raw()
        self.assertFalse(embedding.bt_standard(raw))
        self.assertTrue(
            any(c.suffix >= c.witness() for c in vertical_caps.vertical(raw))
        )
        self.assertIsNone(arm_guard_multi.failure(raw))
        self.assertTrue(whole_guard.check(t)["comparisons"])
        self.check_case(t)

    def test_earlier_price_and_multiple_gates(self):
        for y in (
            (
                1,
                3,
                6,
                12,
                13,
                2,
                5,
                11,
                9,
                16,
                23,
                25,
                23,
                25,
                16,
                23,
                25,
                23,
                24,
                22,
                33,
                44,
                46,
                44,
                46,
                32,
                51,
                70,
                72,
                70,
                72,
            ),
            (
                1,
                3,
                6,
                12,
                13,
                2,
                5,
                11,
                23,
                31,
                18,
                28,
                38,
                45,
                55,
                65,
                28,
                38,
                45,
                48,
                54,
                66,
                71,
            ),
        ):
            self.assertEqual(nested.inspect(y).kind, "exterior")
            strict_alias.certify(y, 2)
            whole_guard.check(y)

    def test_shared_and_shadow(self):
        y = (1, 3, 8, 7, 16)
        u = cold_shared.SharedProjection(y)
        self.assertFalse(weak_y.standard(u.shadow))
        b = cold_shared.predict(y, verify=True)
        self.assertEqual(cold_shared.invert_digits(b), y)


if __name__ == "__main__":
    unittest.main()
