"""低接前重读已处理过的保护界，包含首次截点以后补回的所有实槽。"""

from collections import Counter

from low.native_bt import _word, show_bt

from . import graded_letters_caps as c
from . import pulse_caps as p, graded_static as ph, graded_named as labels
from .graded_preledger import cases, phase


def check_segment(A, q, s, S, st):
    d, h = c.split(s[-1])
    lo = s[:-1] + (c.ref(q, d - 1),) if d and not h else s
    touches = 0

    def visit(t, start, path, first=False):
        nonlocal touches
        for z, col in enumerate(t, start):
            if first and col[0][0] == q and s in set(p.weights(col, z)):
                raise ArithmeticError(("front", q, s, col))
            hot = False
            for i, ((u, H), w) in enumerate(zip(col, p.weights(col, z))):
                if u in path:
                    if w > s:
                        hot = True
                    if lo <= w <= s:
                        st["hit"] += 1
                        st["positive" if s[-1] else "bare"] += 1
                        touches += 1
                        if w != lo or i + 1 != len(col):
                            raise ArithmeticError(
                                ("not terminal or not lower", q, s, z, i, w)
                            )
                if H:
                    visit(H, z + 1, path.copy())
            if hot:
                path.add(z)

    visit(A, q + 1, {q}, True)
    if touches > 1:
        st["multiple"] += 1
    a = c.cutthrough(A, q, s)
    if A != a:
        st["short"] += 1
    v = ph.cover(A, q, s, S)
    if v != A:
        raise ArithmeticError(("not fixed", q, s, show_bt(A), show_bt(v)))


def inspect(t, st):
    def local(f, S, start):
        for i, col in enumerate(f):
            q = len(S)
            S = ph.append(S,col) if q else labels.ROOT
            if S[-1] and i + 1 < len(f) and f[i + 1][0][0] == q:
                for H in ph.local_list(f,i,q):
                    if ph.port(col,q,H) is None:
                        continue
                    j = p._high(f, i + 1, q, H, start)
                    if j == i + 1:
                        continue
                    st["active"] += 1
                    assert H != c.pure_top(f, i, q, ph.line(col,q))
                    check_segment(f[i + 1 : j], q, H, S, st)
            for _, h in col:
                if h:
                    local(h, S, q + 1)

    local(t, (), 0)


def audit(d=1, n=120, seed=377, mode=0, limit=90):
    st = Counter()
    for t in cases(d, n, seed, mode):
        if not all(t[1:]) or len(tuple(_word(t))) > limit:
            continue
        try:
            inspect(phase(t), st)
        except Exception:
            print("FAIL", show_bt(t), flush=True)
            raise
        st["terms"] += 1
    return st


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))
