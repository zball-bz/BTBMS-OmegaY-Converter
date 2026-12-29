"""比较 BT 的真实取支、下一位判定和逐帽最小起点。"""

import unittest
from collections import Counter
from itertools import islice

from experimental import all_y_checks, stream_checks, support_checks
from full import direct_support, template_support
from full.embedding import LIMIT
from low.native_bt import _prefix, _word, bt_step, parse_bt, reachable
from low.stream_bt import Prefix, children, continuations, reachable_stream


class NativeStreamTests(unittest.TestCase):
    def test_native_enumeration_including_roots(self):
        seen = Counter()

        def walk(t, size):
            stream_checks.check(t, seen)
            if size < 5:
                for child in children(LIMIT, t):
                    walk(child, size + 1)

        walk((), 0)
        self.assertEqual(seen["standard"], 1 + 1 + 2 + 6 + 21 + 83)
        self.assertGreater(seen["rejected"], 0)

    def test_caps_from_other_endpoints(self):
        for s in ["∅", "(0)", "(0)(0)", "(0)(1)", "(0)(1,1)", "(0)(1^(2,2)(2,1))"]:
            a = parse_bt(s)
            self.assertTrue(reachable_stream(LIMIT, a))
            self.assertTrue(reachable_stream(a, a))
            self.assertFalse(reachable_stream(a, a + ((),)))
            self.assertEqual(list(children(a, a)), [])
            if a:
                for m in range(4):
                    v = bt_step(a, m)
                    self.assertTrue(reachable_stream(a, v))
                    self.assertEqual(reachable(a, v), reachable_stream(a, v))
        with self.assertRaises(ValueError):
            list(continuations(LIMIT, parse_bt("(0)(2)")))

    def test_cross_level_period(self):
        cases = [
            "(0)(1^(2,2))",  # 父是严格宿主，普通步。
            "(0)(1^(2,2)(2))",  # 末列给宿主一裸，父非紧前列。
            "(0)(1^(2,1,1))",
            "(0)(1^(2,2)(2,1),1^(2))(2^(3,2))",
            "(0)(1)(1)",
            "(0)(1)",
        ]
        for b in map(parse_bt, cases):
            self.assertTrue(reachable(LIMIT, b))
            w = tuple(_word(b))
            t = Prefix()
            for k in w[:-1]:
                t.take(k)
            for m in (2, 4, 7, 11):
                a = bt_step(b, m)
                suffix = tuple(_word(a))[len(w) - 1 :]
                self.assertEqual(tuple(islice(t.lower(w[-1]), len(suffix))), suffix)
                self.assertTrue(reachable_stream(b, a))
                self.assertTrue(reachable_stream(LIMIT, a))

    def test_views_and_prefixes(self):
        for t in [
            parse_bt("(0)(1^(2,2)(2))(2,1^(3,1))"),
            parse_bt("(0)(1^(2,1))(2^(3,2,2))"),
            parse_bt("(0)(1^(2,2))(2,1,2)"),
            parse_bt("(0)(1^(2,2)(3))(0)"),
            parse_bt("(0)(1^(0))"),
        ]:
            for m in range(1, len(tuple(_word(t))) + 1):
                a = _prefix(t, m)
                self.assertEqual(reachable_stream(LIMIT, a), reachable(LIMIT, a))

    def test_support_witness(self):
        t = parse_bt("(0)(1,1)(2^(3,2),2)(3,3)(4,4)(5,1)")[1:]
        self.assertEqual(direct_support.support(t), template_support.analyze(t).minimum)
        for d in ((), ((),), parse_bt("(1,1)(2,1,2)"), parse_bt("(1,1)(99)")):
            with self.assertRaises(template_support.InvalidBlock):
                direct_support.support(d)
        c = Counter()
        for t in children(LIMIT, parse_bt("(0)(1,1)")):
            support_checks.once(t[1:], c)
        self.assertGreater(c["least"], 0)

    def test_raw_ordinary_words(self):
        data = all_y_checks.audit((), 4, 4)
        self.assertEqual(data["counts"][2], 4)
        self.assertGreater(data["stats"]["many"], 1)
        self.assertGreater(data["stats"]["no_two"], 1)
