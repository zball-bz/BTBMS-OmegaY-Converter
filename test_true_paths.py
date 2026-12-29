"""多层真支的整数公式、闭端及裸端的回读和按位求值。"""

import unittest
from collections import Counter
from itertools import product

from convert import compute
from experimental import chain_route as r
from experimental import grade_gap as gp
from experimental import graded_letters as g
from experimental.branch_chain import Chain
from experimental.branch_chain_checks import check, panels, true_path, two
from experimental.branch_tail import Ordinary, Tail
from full import grades as gr
from full import weak_y as w


class TruePaths(unittest.TestCase):
    def test_size(self):
        for m in range(10):
            f = Chain.path(m, *((1,) * m))
            self.assertEqual(f.size, (8 << m) + 1)
            self.assertEqual(f.atoms, 2 + (m + 1) * (m + 2))
            self.assertEqual(f.digit(0), 1)
            self.assertEqual(f.digit(1), m + 3)
        z = Chain.path(48, *((1,) * 48))
        self.assertEqual(z.digit(z.size - 1).bit_length(), 913)
        self.assertEqual(z.digit(34), 19653)

    def test_second_branch(self):
        for d, n in product((0, 1, 2, 6, 20, 10**22), (0, 1, 2, 5)):
            t = r.parse(f"M[{d}][{n}]")
            y = two(d, n)
            self.assertEqual(t.y(), y)
            self.assertEqual(tuple(t.digit(i) for i in range(t.size)), y)
            self.assertEqual(r.from_y(y), t)
            self.assertEqual(r.from_bt(t.code()), t)

    def test_chain(self):
        for d, ns in ((2, (1, 1)), (3, (0, 1, 2)), (5, (1, 0, 0, 2)), (3, (1, 1, 1))):
            p = Chain.path(d, *ns)
            check(p, true_path(d, ns), Counter())
            s = p.y()
            cuts = [i for i in range(1, len(s)) if s[i - 1] > s[i]]
            self.assertEqual(cuts, [p.offset(i) for i in range(p.leaves)])

    def test_pure_implicit(self):
        f = Chain.path(50, 0, 10**65, 0, 10**45)
        i = f.size - 1
        self.assertEqual(f.levels, (50, 48, 47))
        self.assertEqual(f.digit(f.offset(1)), 52)
        self.assertLess(f.digit(i - 1), f.digit(i))
        self.assertEqual(r.parse(r.signature(f)), f)

    def test_tail(self):
        for term in ("0/1", "0/2", "3/1/0/2/0", "2/1/1/1"):
            k = r.parse(term)
            u = k.previous()
            self.assertEqual(u.code(), gr.step(k.code(), 0))
            self.assertEqual(k, r.from_y(k.y()))
            self.assertEqual(k, r.from_bt(k.code()))
            self.assertEqual(g.invert(gr.decode(k.code())), k.y())

    def test_interlacing(self):
        for k in (Tail((), (), 1), Tail((3,), (1,), 2)):
            for n in (0, 1, 2):
                b = k.branch("B", n)
                y = k.branch("Y", n)
                self.assertEqual(y.y(), w.step(k.y(), n))
                self.assertEqual(b.code(), gr.step(k.code(), n))
                self.assertLess(b.code(), y.code())
                self.assertLess(y.code(), gr.step(k.code(), n + 1))
                check(b, gr.decode(b.code()), Counter())
                check(y, gr.decode(y.code()), Counter())

    def test_large_period(self):
        n = 10**80
        f = r.parse("K[3;2]/Y" + str(n))
        self.assertEqual(f.size, 4 + 7 * (n + 1))
        self.assertEqual(f.digit(f.size - 1), 8 * n + 9)
        self.assertEqual(f.digit(f.size - 7), 8 * n + 2)
        self.assertEqual(r.parse(r.signature(f)), f)

    def test_ordinary(self):
        for t in ["J[3^2,2;2](0)(1)", "J[3;2](0)(1^(2,2))", "J[;2](0)"]:
            k = r.parse(t)
            self.assertIsInstance(k, Ordinary)
            check(k, gr.decode(k.code()), Counter())
            self.assertEqual(r.from_y(k.y()), k)
            self.assertEqual(r.from_bt(k.code()), k)
            self.assertEqual(r.parse(r.signature(k)), k)

    def test_reject(self):
        for s in ("P[2^1;2]", "K[2;3]", "1/0/1/0", "J[;1](0)(1^(2,1))"):
            with self.assertRaises(ValueError):
                r.parse(s)
        with self.assertRaises(ValueError):
            r.from_y((1, 4, 17, 18, 2, 6, 23, 38, 40, 5, 8, 11))
        with self.assertRaises(ValueError):
            r.from_bt(gp.parse_bt("(0)(1,1,1)"))

    def test_roundtrip(self):
        z = compute("chain", "M[2][1][1]")
        self.assertEqual(z["size"], 33)
        self.assertEqual(z["atoms"], 14)
        self.assertEqual(compute("chain-y", z["y"])["bt"], z["bt"])
        self.assertEqual(compute("chain-bt", z["bt"])["y"], z["y"])
        self.assertTrue(z["roundtrip"])
        c = compute("chain", "128/1*128", compact=True, at="0,1,2,3,4")
        self.assertEqual(c["size"], (1 << 131) + 1)
        self.assertTrue(c["parameter_check"])
        self.assertFalse(c["roundtrip"])

    def test_recursion(self):
        self.assertEqual(panels(5, 12)["checked"], 12)


if __name__ == "__main__":
    unittest.main()
