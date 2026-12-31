"""Enumerate §2 cuts literally, without floor queries or a maximum return root.

The integer-to-column reader and address encoding are shared with weak_y.
Run with python3 -B -m experimental.address_cut_checks.
"""

from collections import Counter
from itertools import product

from full import weak_y as w


class FiniteCuts:
    """Each list stores just the part before the infinite (i,d) tail."""

    def __init__(self, table):
        self.table = table
        self.rows = []
        self.segments = {}
        for i, column in enumerate(table):
            real = set()
            for q, a in enumerate(column):
                real.update(self.segment(q, a))
            real.discard(())
            extra = {w.extend(h, i, d) for h in real for d in range(w.degree(h))}
            self.rows.append(((), *sorted(real | extra)))

    def segment(self, i, a):
        if (i, a) not in self.segments:
            rows = tuple(t for t in self.rows[i] if t <= a)
            if a and a[0][1] == i:
                rows += tuple(w.extend((), i, d) for d in range(w.degree(a) + 1))
            if rows[-1] != a:
                raise AssertionError(("unavailable cap", i, a))
            self.segments[i, a] = rows
        return self.segments[i, a]

    def cut(self, i, a, b):
        return max(t for t in self.segment(i, a) if t <= b)

    def restore(self, column):
        result = [()] * len(column)
        high = ()
        for q in reversed(range(len(column))):
            if column[q] > high:
                high = result[q] = column[q]
                for i, a in enumerate(self.table[q]):
                    result[i] = self.cut(i, a, high)
        return tuple(result)

    def copy(self, i, z, column):
        def move(h):
            g = ()
            for j, d in w.pairs(h):
                g = w.extend(g, j if j < i else j + z - i, d)
            return g

        b = move(column[i])
        middle = tuple(self.cut(v, self.table[z][v], b) for v in range(i, z))
        return column[:i] + middle + tuple(map(move, column[i:]))


def audit_word(y, counts):
    table, profiles = w.packed(y, check=False)
    finite = FiniteCuts(table)
    # In addition to testing every native prediction used on a matched prefix,
    # check the full return criterion, not just the fastest controlling return.
    valid = True
    z = len(table) - 1
    matched = []
    for b in range(1, z):
        for a in range(b):
            if table[b][:a] != table[a]:
                continue
            for t in range(b + 1, z + 1):
                source = table[t - b + a]
                prediction = finite.copy(a, b, source)
                if prediction != w._copy(profiles, table, source, a, b - a):
                    raise AssertionError(("gap", y, a, b, t))
                counts["predictions"] += 1
                if source[a] and source[a][0][1] == a:
                    counts["above_entire_gap"] += 1
                if prediction != table[t]:
                    if prediction[::-1] < table[t][::-1]:
                        valid = False
                    break
            else:
                matched.append((a, b))
    if valid != w.standard(y):
        raise AssertionError(("standard", y, valid))
    counts["words"] += 1
    if not valid:
        return
    counts["standard"] += 1
    for column in table:
        if finite.restore(column) != column:
            raise AssertionError(("record", y, column))
        counts["columns"] += 1

    # Test both compositions only when the intervening columns match.
    for a, b in matched:
        u = z - b + a
        for q in range(a + 1):
            if table[u][:q] != table[q]:
                continue
            for c in table[q + 1:]:
                left = finite.copy(a, b, finite.copy(q, u, c))
                if left != finite.copy(q, z, c):
                    raise AssertionError(("composition", y, q, a, b, c))
                counts["composition"] += 1
        if u == b and table[z][:b] == table[b]:
            for c in table[a + 1:]:
                d = finite.copy(a, b, c)
                if finite.copy(a, b, d) != finite.copy(b, z, d):
                    raise AssertionError(("period", y, a, b, c))
                counts["period"] += 1


def audit(length=6, digits=8):
    counts = Counter()
    for n in range(1, length + 1):
        for rest in product(range(1, digits + 1), repeat=n - 1):
            audit_word((1,) + rest, counts)
    return dict(sorted(counts.items()))


if __name__ == "__main__":
    print(audit())
