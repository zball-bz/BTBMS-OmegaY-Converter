"""真实保护入口经低接以后，直接重算两边未补的首截。"""

from collections import Counter

from low.native_bt import _copy, _word, show_bt

from . import graded_letters_caps as g
from . import graded_preledger as pre
from . import graded_static as ph
from . import pulse_caps as pc
from .move_caps import _end, _first


def descend(c, stack):
    return tuple((p, ph.low(h, False, stack) if h else ()) for p, h in c)


def children(body, anchor, stack, back=False):
    """只办当前根高正文的低接，不先作根自己的低接。"""
    base = len(stack)
    x = base - 1
    head = descend(anchor, stack)

    def one(z, i, xstate):
        q = base + i
        c = z[i]
        if not xstate[q] or not c[0][1]:
            return z
        u = c[0][0]
        parent = head if u == x else z[u - base]
        force = ph.low_gate(c, q, parent)
        if force is None:
            return z
        return g.wrap(z, i, q, c, force, back)

    t = body
    out = []
    i = 0
    while i < len(t):
        c = t[i]
        stack = ph.append(stack, c)
        if back:
            t = one(t, i, stack)
        out.append(tuple((p, ph.low(h, back, stack) if h else ()) for p, h in c))
        i += 1
    z = tuple(out)
    if not back:
        for i in reversed(range(len(z))):
            z = one(z, i, stack)
    return z


def fee(s, x, stack):
    return tuple(
        pc.price(ph.low(pc.mount(h, x), False, stack), x) if h else () for h in s
    )


def bridge(A, V, x, y, s, src, dst, left, right, st, pure=False):
    I = g.cutthrough(V, y, s)
    J = g.cutthrough(A, x, s)
    if pure:
        assert not A and not I
    else:
        P = ph.close(_first(_copy(V, y, x + 1 - y), x)[0], src)
        assert V <= _copy(P, x, y - x)
        assert ph.cover(P, x, s, src) <= A
    assert I <= _copy(J, x, y - x), ("raw", x, y, s, I, J)
    C = ph.cover(V, y, s, dst)
    assert C <= _copy(A, x, y - x)
    a = children(A, left, src)
    v = children(V, right, dst)
    c = children(C, right, dst)
    sw = fee(s, x, src)
    sy = fee(s, y, dst)
    assert sw == sy
    assert c <= _copy(a, x, y - x), ("extension", s, C, A, c, a)
    i = g.cutthrough(v, y, sy)
    k = g.cutthrough(c, y, sy)
    j = g.cutthrough(a, x, sw)
    assert i == k, ("inner", s, x, y, V, I, C, v, c, i, k)
    assert i <= _copy(j, x, y - x), ("target", s, x, y, a, v, i, j)
    st["doors"] += 1
    st["pure"] += int(pure)
    st["A"] += bool(A)
    st["V"] += bool(V)
    st["internal"] += bool(I and I != V)
    st["hit"] += int(I != V)
    st["C"] += int(C != I)
    st["moved"] += int(a != A or v != V)
    st["inner & move"] += int(I != V and (v != V or c != C))
    st["new"] += int(sw != s)


def inspect(t, st, stack=()):
    base = len(stack)
    frames = ph.paths(t, stack) if stack else ph.paths(t[1:], ph.names.ROOT)
    for i, c in enumerate(t):
        x = i + base
        src = frames[: x + 1]
        if src[x]:
            j = i + 1
            while j < len(t) and t[j][0][0] == x:
                y = base + j
                r = t[j]
                s = pc._force(r, x, y)
                Z = ph.port(c, x, s)
                if (
                    Z is not None
                    and all(g.earlier(v, x) for v in s)
                    and r == g.target(s, x, Z, x, y)
                ):
                    j0 = pc._high(t, i + 1, x, s, base)
                    A = t[i + 1 : j0]
                    V = t[j + 1 : pc._high(t, j + 1, y, s, base)]
                    m = ph.line(c, x)
                    pure = m.open and g.pure_top(t, i, x, m) == s
                    bridge(A, V, x, y, s, src, frames[: y + 1], c, r, st, pure)
                j = _end(t, j + 1, y)
        for _, h in c:
            if h:
                inspect(h, st, src)


def run(d=2, n=100, seed=611, mode=0, limit=88, after=350):
    st = Counter()
    seen = set()
    for t in pre.cases(d, n, seed, mode):
        if t in seen or not all(t[1:]) or len(tuple(_word(t))) > limit:
            continue
        seen.add(t)
        u = ph.upper(t)
        if len(tuple(_word(u))) > after:
            continue
        try:
            inspect(u, st)
        except Exception:
            print("FAIL", show_bt(t), show_bt(u), flush=True)
            raise
        st["terms"] += 1
    return dict(st)


if __name__ == "__main__":
    import sys

    print(run(*map(int, sys.argv[1:])))
