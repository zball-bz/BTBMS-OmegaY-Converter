"""单列任意笔闭附高的数值公式、反读与真实过程。"""

import unittest
from unittest.mock import patch

from convert import compute
from experimental import bridge_trace
from experimental import closed_column as c
from experimental import closed_column_checks as check
from experimental import graded_letters as g
from low.native_bt import parse_bt, show_bt
from low.plain_y import parse_y, show_y


class ClosedColumnTests(unittest.TestCase):
    def test_all_phases(self):
        y = (1, 3, 10, 11, 2, 5, 15, 24, 51)
        stages = {
            "B0": "(0)(1^(2,2),1^(2),1)",
            "B1": "(0)(1^(2,2))(2^(3,3),2^(3),2)",
            "U": "(0)(1^(2,2))(2^(3,3),2^(3))(3^(4,4),3^(4),3)",
            "T": "(0)(1^(2,2))(2^(3,3),2^(3))(3,2^(4,4),2^(4))(4^(5,5),4^(5),4)",
        }
        b = parse_bt(stages["B0"])
        self.assertEqual(c.translate(b, True), y)
        self.assertEqual(c.translate(y), b)
        for label, text in (("trace-y", show_y(y)), ("trace-bt", show_bt(b))):
            rec = compute(label, text)
            self.assertTrue(rec["roundtrip"])
            self.assertEqual(rec["epsilon_terms"][0]["strong"], "1,2,5,15,24,51")
            row = rec["self_returns"][0]
            self.assertEqual(row["stages"], stages)
            self.assertEqual(row["y_head"], "4,9,24,38,79")
            self.assertEqual(row["addresses"][6]["paid"][-1], (5, ((5, 0),)))

    def test_ordinary_forests_and_last_pure(self):
        for key in [
            "C[3@(0)(1)/2/1@(0)(1,1)/0]",
            "C[2/1@(0)(1)/1]",
            "C[1@(0)/1]",
            "C[3/3/1]",
            "C[1/1/0/0/0]",
            "C[0]",
            "C[0/0/0/0]",
        ]:
            q = compute("column-bt", key)
            a = parse_y(q["y"])
            t = c.build_bt(c.parse_symbolic(key))
            self.assertEqual(compute("column-y", q["y"], compact=True)["bt"], key)
            self.assertEqual(compute("column-y", q["y"])["bt"], show_bt(t))
            self.assertEqual(c.translate(a), t)
            self.assertEqual(c.translate(t, True), a)
            self.assertEqual(g.invert(t), a)
            self.assertEqual(g.predict(a), t)

    def test_very_high_plain(self):
        d = 10**180
        descriptor = f"C[{d}/1@(0)/0@(0)/0]"
        with patch.object(
            c, "build_bt", side_effect=AssertionError("expanded large degree")
        ):
            x = compute("column-bt", descriptor)
            self.assertEqual(parse_y(x["y"])[1], d + 2)
            self.assertEqual(
                compute("column-y", x["y"], compact=True)["bt"], descriptor
            )

    def test_strict_support(self):
        for arg in [
            "C[1/2]",
            "C[]",
            "C[1@]",
            "C[0@(0)(1^(2,2))]",
            "C[1@(0)(1^(2,2)(2,2))]",
        ]:
            with self.assertRaises(ValueError):
                c.parse_symbolic(arg)
        for v in ["(0)(1^(2,1))", "(0)(1^(2,2)(2,1))", "(0)(1)(1)"]:
            with self.assertRaises(ValueError):
                c.read_bt(parse_bt(v))
        for v in [(1,), (1, 2, 3), (1, 2, 4, 7), (1, 3, 4, 2, 5, 8, 10)]:
            with self.assertRaises(ValueError):
                c.read_y(v)

    def test_nested_actual_names(self):
        y = (1, 4, 5, 2, 6, 11, 4, 10, 17, 27, 30, 26, 36, 49, 52, 8, 9, 11)
        a = bridge_trace.inspect(y)
        b = bridge_trace.inspect(parse_bt(a["bt"]), True)
        self.assertEqual(a["y"], b["y"])
        self.assertIn((1,), [q["epsilon_names"] for q in a["self_returns"]])
        self.assertTrue(any(q["depth"] >= 2 for q in a["self_returns"]))

    def test_small_grid(self):
        self.assertEqual(check.audit(1, 2, 0)["seen"], 44)
        self.assertEqual(bridge_trace.inspect(())["self_returns"], [])
