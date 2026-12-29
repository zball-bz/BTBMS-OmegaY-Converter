"""多次换父的公式、真实复制、共尾反例及两条独立试算。"""

import unittest
from collections import Counter

from convert import compute, pair
from experimental import jump_letters as jump
from experimental import serial_letters as serial
from experimental.positive_branches import check, insert
from experimental.positive_triangle import Triangle, lift, reduce, settle
from full import grades as gr
from full import raw_steps as raw
from full.return_checks import check_pair, inspect
from full.return_cover import initial
from full.return_ports import ports
from full.return_rows import Relay, translate
from low.native_bt import parse_bt, show_bt


class ReturnTests(unittest.TestCase):
    def test_first_repair(self):
        for a, t in [
            (37, "(0)(1^(2,2))(2^(3,2),2,1,1)"),
            (38, "(0)(1^(2,2))(2^(3,2),2,1^(3))"),
        ]:
            y = (1, 3, 8, 18, a)
            q = Triangle.from_y(y)
            b = parse_bt(t)
            self.assertEqual(translate(y), b)
            self.assertEqual(translate(b, True), y)
            self.assertEqual(jump.predict(y), b)
            self.assertEqual(serial.predict(y), b)
            self.assertEqual(pair("y", y, roundtrip=True)[1], b)
            self.assertEqual(pair("bt", b, roundtrip=True)[0], y)
            self.assertEqual(q.bt(), b)
            bad = reduce(lift(q.expose()))
            self.assertEqual(bad[:-1], q.form())
            self.assertEqual(settle(q.expose()), q.form())
            for n in (1, 2, 3, 4):
                f = Triangle(raw.step(q.a, n)).form()
                self.assertLess(f, bad[:-1])
                self.assertLess(gr.step(q.form(), n), f)
                self.assertLessEqual(f, gr.step(q.form(), n + 1))
            self.assertEqual(check(y, (2, 3, 5), native=True)[0], a - 36)

    def test_last_cost_is_not_always_new(self):
        q = Triangle.from_y((1, 3, 8, 18, 28))
        v = q.expose()
        self.assertNotEqual(lift(v), v)
        self.assertEqual(lift(v)[:-1], lift(v[:-1]))
        self.assertEqual(settle(v), lift(v))

    def test_many(self):
        v = Relay((2,), ((3, (0,)), (1, (1, 0)), (0, (1,))), 0)
        y, b = check_pair(v, True)
        self.assertEqual(y, (1, 4, 17, 77, 372, 1907, 10265, 57312, 328358))
        self.assertEqual([p for p, h in b[-1]], [3, 3, 3, 1, 1, 0, 0])
        self.assertEqual(compute("group-y", ",".join(map(str, y)))["groups"], v.groups)
        self.assertEqual(compute("group-bt", show_bt(b))["y"], ",".join(map(str, y)))
        z = Relay((3, 2, 2), ((2, (0,)), (1, (1, 0))), 1)
        check_pair(z, True)

    def test_real_upper(self):
        for v in [
            Relay((1,), ((2, (0,)), (1, (0,)), (0, (0, 0))), 0),
            Relay((3, 2), ((3, (1, 0)), (2, (1,)), (1, (0,))), 1),
        ]:
            st = Counter()
            z = initial(v, 1, True).check(st)
            for n in (2, 1, 0, 2):
                z = z.step(n).check(st)
            self.assertGreater(st["fees"], 0)
            u = ports(v)
            self.assertGreater(u["early"], 0)
            self.assertEqual(u["front"], v.span)

    def test_true_profiles(self):
        v = Relay((2,), ((4, (0,)), (3, (1, 0)), (1, (1, 0))), 1)
        z = v.form()
        st = Counter()
        for n in (3, 1, 2, 2, 1, 0, 1):
            z = gr.step(z, n)
            inspect(gr.decode(z), v, 3, st)
        self.assertGreater(st["reset"], 0)

    def test_limit(self):
        for v in [
            Relay((1,), ((1, (0,)),), 0, 0),
            Relay((3,), ((2, (1,)), (1, (2,))), 1, 1),
            Relay((3, 2), ((4, (1, 0)), (3, (0,))), 1, 1),
            Relay((3,), ((4, (0,)), (2, (1,))), 1, 0),
        ]:
            check_pair(v, True)
            for n in range(1, 5):
                a = v.repeat(n)
                self.assertEqual(a.table(), raw.step(v.table(), n))

    def test_bad_parameters(self):
        for params in [
            ((), ((1, (0,)),), 0),
            ((2,), ((1, ()),), 0),
            ((2,), ((1, (0, 1)),), 0),
            ((2,), ((1, (0,)), (1, (0,))), 0),
            ((2,), ((1, (0,)),), 2),
            ((2,), ((1, (0,)),), 1, 0),
            ((2,), ((2, (0,)),), 0, 2),
            ((3,), ((1, (0,)), (2, (1,))), 0),
        ]:
            with self.assertRaises(ValueError):
                Relay(*params)
        self.assertIsNone(Relay.read(False, (1, 3, 8, 18, 36)))
        self.assertIsNone(Relay.read(True, parse_bt("(0)(1)")))

    def test_second_path(self):
        y = (1, 3, 9, 24, 57)
        b = serial.predict(y)
        self.assertEqual(serial.invert(b), y)
        self.assertEqual(Triangle.from_y(y).bt(), b)
        self.assertFalse(compute("serial-bt", show_bt(b))["exact"])
        self.assertEqual(compute("serial", "1,3,9,24,57")["bt"], show_bt(b))

    def test_double_shift(self):
        y = (1, 3, 9, 16, 25)
        q = Triangle.from_y(y)
        f = q.form()
        a, b = (Triangle(raw.step(q.a, n)).form() for n in (2, 3))
        self.assertNotEqual(insert(f, a), b)
        self.assertEqual(check(y, (2, 3, 4), native=True), (1, (False, False)))

    def test_constant_tip(self):
        for y in [(1, 4, 16, 66, 67), (1, 3, 7, 8)]:
            b = Triangle.from_y(y).bt()
            self.assertEqual(pair("y", y, roundtrip=True)[1], b)
            self.assertEqual(pair("bt", b, roundtrip=True)[0], y)


if __name__ == "__main__":
    unittest.main()
