"""动态轮次逐项核验。所有比较直接使用实际表，见 graded_round.md。"""

from collections import Counter

from low.native_bt import _word, show_bt

from . import graded_letters_caps as g
from . import graded_letters_checks as sample
from . import pulse_caps as pc


def interval(t, i, q, row):
    if not row or not row.open or i + 1 == len(t) or t[i + 1][0][0] != q:
        return None
    a = pc.price(t[i + 1][0][1], q + 1)
    d, v = g.split(a)
    if not d or v:
        return None
    limit = pc.raise_grade(row.grade, a)
    if limit[0] != a:
        return None
    n = 0
    for p, h in t[i + 1]:
        if p != q or pc.price(h, q + 1) != a:
            break
        n += 1
    return limit if n >= len(limit) else None


def low_condition(t, i, q, force, back, st):
    """最低档两个局部条件。先把原首棵压到 q+1。"""
    j = pc._high(t, i + 1, q, pc.SINGLE, q - i)
    A = t[i + 1 : j]
    assert not back or not A, ("uncapped low", q, A)
    if j == len(t) or t[j][0][0] != q:
        assert not (back and force), ("no required lower entry", q)
        return
    k = g._end(t, j + 1, q + 1)
    W = g._copy(t[j:k], q + j - i, i + 1 - j)
    B = ((q, ()),) + g._copy((t[i],), q, 1)[0]
    assert W[0] <= B, ("exceeds lower entry", q, W, B)
    if force and back:
        assert W[0] == B
    if W[0] != B:
        return
    m = pc._high(W, 1, q + 1, pc.SINGLE, q + 1)
    V = W[1:m]
    assert not any(name == q for name in all_names(V)), ("old low", q, W)
    if not back:
        assert V <= g._copy(A, q, 1), ("return low", q, A, W)
    st["low_equal"] += 1


def all_names(t):
    for c in t:
        for p, h in c:
            yield p
            if h:
                yield from all_names(h)


def audit_terms(terms, *, union=False, local=True):
    st = Counter()
    action, process, wrap, ordinary = g.action, g.process, g.wrap, pc.wrap

    def visit(t, i, q, H, row, stack, back):
        before = interval(t, i, q, row)
        if row:
            assert before == g.pure_top(t, i, q, row)
        v = action(t, i, q, H, row, stack, back)
        after = interval(v, i, q, row)
        assert (before == H) == (after == H), ("skip", q, H, t, v)
        if before == H:
            st["skip"] += 1
        if t != v:
            st["down" if back else "up"] += 1
        return v

    def first(t, i, q, x, s, R, force, protected, back, stack=()):
        v = process(t, i, q, x, s, R, force, protected, back, stack)
        if not protected and q == x:
            a = s[-1]
            assert s == (a,) * len(s) and g.split(a)[1] == () and a
            for w in (t, v):
                assert i + 1 < len(w) and w[i + 1][0][0] == q
                Q = pc._force(w[i + 1], q, q + 1)
                assert Q[0] == a and Q >= s, ("top", q, w)
            st["pure"] += 1
            st["repeat"] += int(len(s) > 1)
        return v

    def checkwrap(t, i, q, c, force, back):
        low_condition(t, i, q, force, back, st)
        v = wrap(t, i, q, c, force, back)
        if t != v:
            st["low_down" if back else "low_up"] += 1
        return v

    def checkordinary(t, i, q):
        low_condition(t, i, q, False, False, st)
        v = ordinary(t, i, q)
        assert v == wrap(t, i, q, t[i], False, False)
        if t != v:
            st["ordinary"] += 1
        return v

    if local:
        g.action, g.process, g.wrap, pc.wrap = visit, first, checkwrap, checkordinary
    previous = None
    try:
        for t in terms:
            try:
                b = g.outer(t, False)
                seed = ((),) + g.top(b[1:], (g.ROOT,), False)
                forward = []

                def collect(old, H, new):
                    assert H in set(g.candidates(new, branches=True)), ("lost", H)
                    forward.append((old, H, new))

                final = g.orders(seed, False, branches=True, trace=collect)
                a = ((),) + g.low(final[1:], (g.ROOT,), False)
                assert ((),) + g.low(a[1:], (g.ROOT,), True) == final, "last layer"
                reverse = []

                def prev(old, H, new):
                    reverse.append((new, H, old))

                assert g.orders(final, True, branches=True, trace=prev) == seed, (
                    "dynamic scan"
                )
                assert forward == reverse[::-1], "mismatched rounds"
                assert ((),) + g.top(seed[1:], (g.ROOT,), True) == b, "top stage"
                assert g.outer(b, True) == t, "outside"
                st["terms"] += 1
                st["rounds"] += len(forward)
                st["max_rounds"] = max(st["max_rounds"], len(forward))
                if not union:
                    continue
                state = t, b, seed, {H: v for u, H, v in forward}, a
                if previous is not None:
                    old, p, x, events, out = previous
                    assert old < t and p < b and x < seed and out < a, (
                        "pipeline",
                        old,
                        t,
                    )
                    left, right = x, seed
                    for H in sorted(
                        events.keys() | state[3].keys(), key=pc.key, reverse=True
                    ):
                        left = events.get(H, left)
                        right = state[3].get(H, right)
                        assert left < right, ("merged", old, H, t, left, right)
                        st["paired_rounds"] += 1
                    st["pairs"] += 1
                previous = state
            except Exception:
                print("failed", show_bt(t), flush=True)
                raise
    finally:
        g.action, g.process, g.wrap, pc.wrap = action, process, wrap, ordinary
    return st


def audit(d=1, n=250, seed=37, limit=100, small=0):
    seq = sample.words(d, small, small) if small else sample.corpus(d, n, seed)
    terms = sorted(
        {t for t in seq if t and () not in t[1:] and len(tuple(_word(t))) <= limit}
    )
    return audit_terms(terms, union=True)


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))
