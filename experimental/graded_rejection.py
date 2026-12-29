"""先取字面实料，查局部写回与原生首次失败，最后才送物理逆门。
按给定前缀和原子预算试探。取样时可拒绝没有本侧低头许可的材料，故不是
对任意未授权首级候选宣称其完全可解。
"""

from collections import Counter
from . import (
    graded_gate as gg,
    graded_letters as g,
    physical_reverse_checks as rev,
    physical_low_image as low,
    graded_static as ph,
    graded_support as sup,
    physical_image as img,
)
from .graded_first_local import active, audit, good, Scope
from .domain_checks import extend
from full import template_self as ts
from low.native_bt import parse_bt, show_bt


def inputs(t, n, st):
    st["visited"] += 1
    if len(t) > 2 and t[-2] in (g.bare(0), g.bare(0, 0)):
        return
    try:
        rows = tuple(rev.cells(t))
    except (IndexError, ValueError):
        return
    st["shape"] += 1
    if len(t) > 1 and t[-1] not in (g.bare(0), g.bare(0, 0)):
        try:
            for v, stack in rows:
                rev.b_test(v, stack, Counter())
        except (IndexError, ValueError):
            pass
        else:
            st["B"] += 1
            yield t
    if n:
        for v in extend(t):
            yield from inputs(v, n - 1, st)


def physical(a):
    low.check_low(a, Counter())
    u = ((),) + ph.low(a[1:], True)
    rev.scan(u, Counter())
    b = ph.upper(u, True)
    assert ph.inflate(b) == a
    return b


def check(t, st, verbose=False, raw=True):
    S = Counter()
    if raw:
        T = t
    else:
        T = ((),) + ph.low(t[1:])
    initial = T
    try:
        hc = sup.canonical(True, g._encode(T))
        T = g._decode(hc)
        Z = g.bread(hc)
        m = len(ts.leaves(True, hc))
        ZY = tuple(g.get(True).tree(v, m) for v in Z)
        Scope(S).apply(ZY)
    except (
        ArithmeticError,
        ValueError,
        AssertionError,
        IndexError,
        KeyError,
        TypeError,
        StopIteration,
        AttributeError,
    ) as err:
        st["omitted"] += 1
        st["filter " + err.__class__.__name__] += 1
        try:
            physical(initial)
        except rev.Outside:
            return
        raise
    st["scope"] += 1
    h = g.ywrite(ZY)
    if g.yread(h) != ZY:
        raise ArithmeticError(("re-read", show_bt(T), h))
    y = (1, 2) + h
    if good(y, 2):
        st["relative"] += 1
        b = physical(T)
        if not ts.last_bare(True, hc):
            assert img.supports(b), ("support lost", show_bt(T), h)
            st["full"] += 1
        return
    for X in range(4, len(y)):
        A, bounds = active(y, X)
        failed = sorted(a for a in bounds if y[X] > a[2])
        if not failed:
            continue
        d, _, _, q, z = failed[0]
        assert q == gg.largest(A, z) and z < X <= z + d
        if A[z][q] < g.P or A[z][2] < g.P:
            st["other"] += 1
            try:
                b = physical(T)
            except rev.Outside:
                return
            if not ts.last_bare(True, hc):
                assert not img.supports(b), ("unsupported", show_bt(T), h)
                st["outer"] += 1
            return
        break
    else:
        raise ArithmeticError(("no failure found", y))
    c = Counter()
    try:
        audit(h, q, z, X, c)
    except Exception:
        print("failed Y", show_bt(T), h, q, z, X, c, flush=True)
        raise
    assert c["tested"] == 1
    st.update(c)
    try:
        low.check_low(T, Counter())
    except (IndexError, ValueError):
        st["bad_low"] += 1
        return
    U = ((),) + ph.low(T[1:], True)
    try:
        rev.scan(U, Counter())
    except (IndexError, ValueError) as e:
        code = e.args[0]
        name = code[0] if type(code) == tuple else code
        mark = (("direct" if c["direct"] else "old"), name)
        st[mark] += 1
        if verbose and st[mark] == 1:
            print(mark, h, q, z, X, show_bt(T), flush=True)
    else:
        raise ArithmeticError(("false positive", show_bt(U), h, q, z))


def run(extra=6, root="(0)", verbose=False, is_t=True):
    st = Counter()
    for t in inputs(parse_bt(root), extra, st):
        try:
            check(t, st, verbose, is_t)
        except Exception:
            print("source", show_bt(t), st, flush=True)
            raise
    return st


if __name__ == "__main__":
    import sys

    print(
        run(
            int(sys.argv[1]),
            sys.argv[2] if len(sys.argv) > 2 else "(0)",
            False,
            (sys.argv[3] if len(sys.argv) > 3 else "T") == "T",
        )
    )
