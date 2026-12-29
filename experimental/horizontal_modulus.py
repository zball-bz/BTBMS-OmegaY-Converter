"""Finite ordinary cofinality moduli for static or basic moving labels.

Usage after placing this file next to dynamic_norm.py
    python3 horizontal_modulus.py 3 1
    python3 horizontal_modulus.py 3 1 --moving

The first bound counts all outer slots, not compact internal atoms.
This is a reference enumerator for small sizes. Its running time is very large.
"""

import sys
from pathlib import Path

base = Path(__file__).resolve().parents[1]
if not (base / "experimental" / "dynamic_norm.py").exists():
    base = Path(__file__).resolve().parents[3] / "output" / "BTBMS-omegaY"
sys.path.insert(0, str(base))
from experimental import dynamic_norm as d


def ordinary(A, n):
    """Outer action on a triangular table with successor last strength."""
    r, k = d.winner(A[-1])
    assert d.is_successor(k)
    unit = A[:-1] + (A[r] + (k[:-1],) + A[-1][r + 1 :],)
    w = len(A) - r - 1
    out = list(A[:-1])
    for j in range(n):
        v = r + w * j
        out.append(unit[-1] if not j else d.copy(out, r, v, unit[-1]))
        for c in A[r + 1 : -1]:
            out.append(d.copy(out, r, v + w, c))
    return tuple(out)


def inputs(m, moving):
    """At most m outer columns, at most m outer slots in total."""
    if m < 2:
        return
    fixed = [()] + [d.closed(j) for j in range(1, m + 1)]

    def grow(table, remaining):
        i = len(table)
        if i == m:
            return

        def put(c, cap):
            t = table + (c,)
            A = d.rows(t)
            if d.admissible(A) and d.parents(A) == t:
                if c and not c[-1][1]:
                    yield A
                yield from grow(t, cap)
            if cap == 0:
                return
            for p in range(c[-1][0] + 1 if c else i):
                keys = fixed if not moving else fixed + [d.K(q) for q in range(p + 1)]
                for e in keys:
                    if c and p == c[-1][0] and c[-1][1] < e:
                        continue
                    yield from put(c + ((p, e),), cap - 1)

        yield from put((), remaining)

    yield from grow(((),), m)


def modulus(m, index, moving=False):
    count = bound = 0
    witness = None
    for A in inputs(m, moving):
        T = d.normalize_table(A)
        if not d.is_successor(d.top(T[-1])):
            continue
        target = d.parents(ordinary(T, index))
        count += 1
        k = bound
        while d.parents(d.normalize_table(ordinary(A, k))) < target:
            k += 1
        if k > bound:
            bound, witness = k, A
    return count, bound, witness


if __name__ == "__main__":
    m, i = map(int, sys.argv[1:3])
    n, bound, witness = modulus(m, i, "--moving" in sys.argv)
    print("m =", m, "i =", i, "tables =", n, "bound =", bound)
