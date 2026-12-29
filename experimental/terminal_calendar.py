"""从末款到早父的真实账本祖先条件。只作有限地址、价格和余列检查。"""

from __future__ import annotations

from collections import Counter

from full import grades as gr

from .terminal_path import Ribbon, bill, price
from .terminal_path_checks import gates


def residue(c, x, threshold):
    return gr.rest(c, x, bill(threshold, x, x + 1), x + 1)


def audit(v, st):
    F, typ = v.settings()
    assert typ == "exit"
    r = Ribbon(v.old.s + v.last[-1:])
    q, m, s = r.q, v.m, v.root
    h = r.r
    E = r.fees
    V = E[q][:-1]
    D = E[r.r - 1] if r.r else ()
    lam = r.s[:s] + (v.pred,) + v.last[s + 1 :]
    R = E[:s] + tuple(price(r, u) for u in lam[s:])
    assert all(R[i] <= E[i] for i in range(s, m + 1))
    assert R[m] == E[m] and R[s] < E[s]
    W = max(R[s:])
    assert W < E[s] and W <= V
    assert all(lam[i] <= r.s[i] for i in range(m + 1))
    assert all(0 <= k < i for i, c in enumerate(E) if i != q for _, k in c if k >= 0)
    assert D <= V
    ancestors = []
    for j in range(m + 1):
        if j <= h:
            a = set()
        elif j <= q:
            a = ancestors[-1] | {j - 1}
        else:
            k = max(u for u in range(q, j) if E[u] >= E[j])
            a = ancestors[k] | {k}
        ancestors.append(a)
        for i in range(j):
            if i not in a:
                assert E[i] < E[i + 1]
                if i >= q:
                    owner = max(k for k in range(i) if E[k] >= E[i])
                    assert owner in a and E[owner] > E[i + 1]
                st["omitted"] += 1
            else:
                st["present"] += 1

    def visit(j, i, pay):
        assert j > i and pay == R[j] and E[i] > pay
        if i < 0:
            return
        if i in ancestors[j]:
            st["natural"] += 1
            return
        assert E[i] < E[i + 1]
        if R[j] < E[j]:
            k = j
            st["at_cover"] += 1
        else:
            assert j > q
            k = max(x for x in range(i + 1, j) if E[x] > pay)
            assert k >= q and k in ancestors[j]
            left = residue(F[j], j, pay)
            assert left and left[0][0] == k
            st["at_return"] += 1
        if k == q:
            assert pay < V
        assert pay < E[k] and k > i
        st["virtual"] += 1
        st["direct" if i < h else "active"] += 1

    j = m
    for i in reversed(range(s, m)):
        if R[i] > R[j]:
            visit(j, i, R[j])
            j = i
    assert R[j] == W
    left = residue(F[s], s, W)
    if left:
        b = left[0][0]
        assert b == max(i for i in range(s) if E[i] > W)
        visit(j, b, W)
        if s > q:
            a = max(i for i in range(q, s) if E[i] >= E[s])
            assert b in (s - 1, a)
            if b > a:
                assert E[b] < E[s]
                assert residue(F[s], s, E[b])[0][0] == a
        else:
            assert b == s - 1
        st["again"] += 1
    else:
        assert s <= h
        st["empty"] += 1
    st["terms"] += 1


def run(d=1, n=3):
    st = Counter()
    for v in gates(d, n):
        if v.settings()[1] != "exit":
            continue
        try:
            audit(v, st)
        except Exception:
            print("FAIL", v.y(), v.label(), v.root, st, flush=True)
            raise
    return dict(st)


if __name__ == "__main__":
    import sys

    print(run(*map(int, sys.argv[1:])))


def stress(d=4, n=10, total=500, seed=81391):
    from random import Random

    from full import weak_y as w

    from .constant_path_checks import random_path
    from .terminal_path import Cut
    from .terminal_ports import release
    from .terminal_profile import Last

    rng = Random(seed)
    st = Counter()
    for _ in range(total):
        z = random_path(rng.randint(1, d), rng.randint(4, n), rng)
        p = len(z.s)
        y = z.y()
        cap = w.moved(z.s[-1], p - 1, 1)
        prof = w.packed(y + (1,), False)[1]
        bound = prof[-1].mass(cap)
        m = rng.randint(1, bound)
        v = Cut(z, w._read(prof, y[-1] + m))
        if v.settings()[1] != "exit":
            continue
        try:
            audit(v, st)
            release(v, 2, 2, 1, st)
            Last(v, 2).check(st)
        except Exception:
            print("FAIL", v.y(), v.label(), v.root, st, flush=True)
            raise
        st["combined"] += 1
    return dict(st)
