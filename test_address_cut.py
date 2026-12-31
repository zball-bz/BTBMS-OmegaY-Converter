"""§2.1–2.2 and (10.8). Test the finite cut, including unbounded tables."""

import unittest

from experimental import graded_letters
from experimental.address_cut_checks import FiniteCuts
from full import grade_order_y, polynomial_y, raw_steps, weak_y
from low.native_bt import show_bt


def own(i, d=0):
    return weak_y.extend((), i, d)


class AddressCutTests(unittest.TestCase):
    def test_record_and_copy_at_doubling_boundary(self):
        prefix = (1, 2, 4, 8)
        y = prefix + (16,)
        L, B, P, Q = map(own, range(4))
        for unpack in (weak_y.packed, polynomial_y.unpack):
            table, profiles = unpack(y, check=True)
            self.assertEqual(table[2:], ((L, B), (L, B, P), (L, B, P, Q)))
            self.assertEqual(grade_order_y.records(table[3]), ((2, P),))
            self.assertEqual(min(table[2][1], profiles[1].floor(P)), B)
            b = weak_y.moved(table[3][2], 2, 1)
            self.assertEqual(b, Q)
            self.assertEqual(min(table[3][2], profiles[2].floor(b)), P)
            prediction = weak_y._copy(profiles, table, table[3], 2, 1)
            self.assertEqual(prediction, table[4])
            self.assertEqual(weak_y._save(profiles, prediction, check=True), 16)
            with self.assertRaisesRegex(ValueError, "返回上界"):
                unpack(prefix + (17,), check=True)
        for word, bt in ((prefix, "(0)(1,1,1)"), (y, "(0)(1,1,1,1)")):
            self.assertEqual(grade_order_y.restore(grade_order_y.encode(word)), word)
            self.assertEqual(show_bt(graded_letters.predict(word)), bt)

    def test_finite_definition_against_all_address_queries(self):
        # Include a true extension below its prefix, empty slots, inherited
        # high rows, a threshold above the entire table and a polynomial band.
        for y in ((1, 1, 1), (1, 2, 4, 8, 16), (1, 3, 10, 11, 2, 5, 15, 24, 51),
                  (1, 5, 26, 134, 115, 284), (1, 12, 156, 157)):
            table, explicit = weak_y.packed(y, check=True)
            _, compressed = polynomial_y.unpack(y, check=True)
            raw = raw_steps.Lookup(table)
            for i, (p, band) in enumerate(zip(explicit, compressed)):
                # All table rows through (i,3), regardless of the test bound.
                segment = ((),) + p.available + tuple(own(i, d) for d in range(4))
                bounds = set(segment)
                bounds.add(own(i + 1))
                bounds.update(weak_y.extend(own(j, d), i + 1, d - 1)
                              for j in range(i + 1) for d in (1, 2, 3))
                for b in bounds:
                    answers = (p.floor(b), band.floor(b), raw.floor(i, b))
                    # The oracle never looks for the largest row below b alone.
                    allowed = [t for t in segment if t <= b]
                    for a in segment:
                        want = max(t for t in allowed if t <= a)
                        for result in answers:
                            self.assertEqual(min(a, result), want, (y, i, a, b))
                for prev, h in zip(segment, segment[1:]):
                    self.assertEqual(p.floor(h, strict=True), prev)
                    self.assertEqual(band.floor(h, strict=True), prev)
                    self.assertEqual(raw.floor(i, h, strict=True), prev)

    def test_all_returns_of_a_doubling_word(self):
        y = tuple(1 << j for j in range(13))
        table, profiles = weak_y.packed(y, check=True)
        self.assertEqual(grade_order_y.restore(grade_order_y.encode(y)), y)
        for j, column in enumerate(table):
            self.assertEqual(column, tuple(map(own, range(j))))
            if j < len(profiles):
                self.assertEqual(profiles[j].mass(own(j)), 1 << j)
        for z in range(1, len(y)):
            for i in range(z):
                for j in range(i + 1, len(y) - z + i):
                    self.assertEqual(weak_y._copy(profiles, table, table[j], i, z - i),
                                     table[j + z - i])

    def test_composition_with_matched_anchors(self):
        # q < a, q = a, genuine extensions, partially filled and empty gaps.
        for y, q, a, b in (((1, 3, 6, 5, 8), 0, 1, 3),
                           ((1, 2, 4, 3, 5), 1, 1, 3),
                           ((1, 3, 8, 6, 3, 8), 1, 1, 4),
                           ((1, 1, 1, 1), 0, 1, 2)):
            table, profiles = weak_y.packed(y, check=True)
            z = len(y) - 1
            u = z - b + a

            def copy(start, stop, column):
                return weak_y._copy(profiles, table, column, start, stop - start)

            self.assertEqual(table[b][:a], table[a])
            self.assertEqual(table[u][:q], table[q])
            self.assertEqual(table[z][:q], table[q])
            for j in range(a + 1, u + 1):
                self.assertEqual(copy(a, b, table[j]), table[j + b - a])
            for column in table[q + 1:]:
                self.assertEqual(copy(a, b, copy(q, u, column)), copy(q, z, column))

    def test_threshold_projection_and_moved_cuts(self):
        for y, a, b in (((1, 2, 4, 8, 16), 0, 2),
                        ((1, 3, 6, 3, 6, 3), 1, 3),
                        ((1, 4, 18, 48, 31, 92, 251, 152), 1, 4),
                        ((1, 4, 19, 101, 578, 3495), 2, 3)):
            table = weak_y.encode(y)
            rows = FiniteCuts(table)
            self.assertEqual(table[b][:a], table[a])

            def move(h):
                return weak_y.moved(h, a, b - a)

            def project(gamma):
                prefix = ()
                for r, d in weak_y.pairs(gamma):
                    if a <= r < b:
                        return weak_y.extend(prefix, a, 0)
                    prefix = weak_y.extend(prefix, r if r < a else r - b + a, d)
                return prefix

            for j in range(a, len(y) - b + a):
                k = j + b - a
                if j > a:
                    self.assertEqual(rows.copy(a, b, table[j]), table[k])
                original = rows.segment(j, own(j, 2))
                image = rows.segment(k, own(k, 2))
                for gamma in image:
                    t = project(gamma)
                    self.assertIn(t, original)
                    for h in original:
                        self.assertEqual(gamma <= move(h), t <= h)
                for cap in original:
                    self.assertIn(move(cap), image)
                    for h in original + (own(j + 1),):
                        self.assertEqual(rows.cut(k, move(cap), move(h)),
                                         move(rows.cut(j, cap, h)))

    def test_period_change_including_partially_filled_gap(self):
        for y, q, z in (((1, 2, 4, 8, 16), 2, 3),
                        ((1, 3, 6, 3, 6, 3), 1, 3),
                        ((1, 3, 10, 37), 1, 2),
                        ((1, 4, 18, 48, 31, 92, 251, 152), 1, 4)):
            table, profiles = weak_y.packed(y, check=True)
            d = z - q
            self.assertEqual(table[z][:q], table[q])
            self.assertEqual(table[z + d][:z], table[z])
            for j in range(q + 1, z + 1):
                c = weak_y._copy(profiles, table, table[j], q, d)
                self.assertEqual(c, table[j + d])
                self.assertEqual(weak_y._copy(profiles, table, c, q, d),
                                 weak_y._copy(profiles, table, c, z, d))
