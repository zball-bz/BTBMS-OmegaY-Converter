"""把物理开口、逆投影和逐行判据独立交叉核对。"""

from collections import Counter

from full.embedding import bt_standard
from low.native_bt import _word, show_bt

from . import graded_letters as main
from . import graded_letters_caps as g
from . import graded_preledger as pl
from . import graded_static as ph
from . import pulse_caps as pc


def panels(t, st, *, wide=False, stack=(g.ROOT,)):
    """低接以前的正式地址登记须给出同一个未付高和同一批必要的保护门。"""
    for c in t:
        q = len(stack)
        r = g.read(c, q, stack)
        if r:
            a = ph.line(c, q)
            m = g.receipt(r)
            if m:
                x, P, R = m
                bound = (x, pc.raise_grade(P, R[0][1]), R[1:])
                if a.mark != bound:
                    raise ArithmeticError(("different cap", q, c, a.mark, bound))
            else:
                if a.mark is not None:
                    raise ArithmeticError(("unexpected cap", q, c, a.mark, r))
            st["certified"] += 1
            if wide:
                for i, f in enumerate(r.marks):
                    for v in ((), g.L(1), g.L(2), g.ref(0, 0)):
                        if v >= f.gamma:
                            continue
                        s = pc.raise_grade(f.P, v)
                        assert ph.port(c, q, s) == f.R, ("erased", q, s, f, c)
                        st["ports"] += 1
        stack += (r,)
        for _, h in c:
            if h:
                panels(h, st, wide=wide, stack=stack)


def run(t, st, *, wide=False, both=False):
    seq = Counter()

    def change(x, i, q, H, y, chains, back):
        u = x[i : ph._end(x, i + 1, q)]
        v = y[i : ph._end(y, i + 1, q)]
        if back:
            u, v = v, u
        k = (q, H, u, v)
        seq[k] += -1 if back else 1
        if seq[k] < 0:
            raise ArithmeticError(("unexpected step", q, H))
        st["reverse" if back else "steps"] += 1

    u = ph.upper(t, trace=change)
    if ph.upper(u, True, change) != t or any(seq.values()):
        raise ArithmeticError("not an inverse")
    if ph.by_waves(t) != u:
        raise ArithmeticError("not the same as global physical")
    panels(u[1:], st, wide=wide)
    f = ph.low(u[1:])
    if f != g.low(u[1:], (g.ROOT,), False):
        raise ArithmeticError("low mismatch")
    if ph.low(f, True) != u[1:]:
        raise ArithmeticError("low inverse mismatch")
    if both:
        y = main.Front(True).value(t)
        assert main.Front(False).value(y) == t
        st["converted"] += 1
    old = g.outer(t, False)
    old = ((),) + g.top(old[1:], (g.ROOT,), False)
    if ph.wave(t, None, False) != old:
        st["different_top"] += 1
    v = g.orders(old, False, branches=True)
    if u != v:
        raise ArithmeticError(("different results", show_bt(v), show_bt(u)))
    st["equal"] += 1


def audit(d=1, n=140, seed=17, mode=0, limit=90, wide=1, both=0):
    st = Counter()
    for t in pl.cases(d, n, seed, mode):
        if not all(t[1:]) or len(tuple(_word(t))) > limit or not bt_standard(t):
            continue
        try:
            run(t, st, wide=bool(wide), both=bool(both))
        except Exception:
            print("failed", show_bt(t), flush=True)
            raise
    return st


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))
