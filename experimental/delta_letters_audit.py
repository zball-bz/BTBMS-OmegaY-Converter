"""逐个检查最高界、强制首列和保护前段。在内部价上使用当前全名栈。"""

from collections import Counter
from low.native_bt import show_bt, _word
from . import delta_letters_caps as cap
from . import delta_letters_checks as source

pc = cap.pc


def audit(t, stack, c, levels):
    if not t:
        return
    k = len(stack)
    assert cap.close_end(t, k, stack) == t, ("end", show_bt(t))
    u = cap.bare_end(t, k, stack)
    assert cap.close_end(u, k, stack) == t
    c["ends"] += 1
    if u != t:
        c["contract"] += 1
    if k == 1 and levels:
        ordinary(t, 0, k, stack, c, levels)
    for i, row in enumerate(t):
        q = i + k
        a = pc.active(row, stack)
        stack += (pc.grade(row, q) if a else None,)
        m = cap.receipt(row, q) if a else None
        if m:
            c["marked"] += 1
            x, P, R = m
            h = pc.raise_grade(P, R[0])
            assert pc._high(t, i + 1, q, h, k) == i + 1, ("high", q, h)
            if len(R) > 1:
                key = cap.target(h, x, R[1:], q, q + 1)
                assert t[i + 1] == key, ("forced", q, key, t[i + 1])
                c["forced"] += 1
            if levels:
                for v in levels:
                    if v[-1] >= R[0] or v != pc.raise_grade(P, v[-1]):
                        continue
                    j = pc._high(t, i + 1, q, v, k)
                    A = t[i + 1 : j]
                    b = cap.through(A, q, v, stack)
                    assert b == A, ("lower", q, v, show_bt(A), show_bt(b))
                    c["lower"] += 1
                    if b and pc.through(b, q, v) != b:
                        c["positive"] += 1
        elif a and levels:
            ordinary(t, i + 1, k, stack, c, levels)
        for _, w in row:
            audit(w, stack, c, levels)


def ordinary(t, i, k, stack, c, levels):
    q = i + k - 1
    for v in levels:
        if not pc.earlier(v[-1], q) or v != pc.raise_grade(stack[q], v[-1]):
            continue
        j = pc._high(t, i, q, v, k)
        A = t[i:j]
        b = cap.through(A, q, v, stack)
        assert b == A, ("ordinary", q, v, show_bt(A), show_bt(b))
        c["ordinary"] += 1
        if b and pc.through(b, q, v) != b:
            c["positive"] += 1


def run(n=700, seed=3890, size=400):
    c = Counter()
    for b in source.rows(n, seed):
        if () in b[1:]:
            continue
        try:
            top = ((),) + cap.top(b[1:], (pc.BASE,), False)
            audit(top[1:], (pc.BASE,), c, None)
            cold = cap.orders(top, False)
            if len(tuple(_word(cold))) > size:
                continue
            levels = sorted(set(pc.available(cold[1:])), key=pc.key)
            audit(cold[1:], (pc.BASE,), c, levels)
            c["words"] += 1
        except:
            print("FAIL", show_bt(b), flush=True)
            raise
    print(c)


if __name__ == "__main__":
    import sys

    run(*map(int, sys.argv[1:]))
