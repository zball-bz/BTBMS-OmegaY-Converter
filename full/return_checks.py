"""多次回父的真实 BT 付款、组数和双向复算。"""

from collections import Counter
from random import Random
from sys import argv
from time import perf_counter

from experimental.fork_rows_cover import o
from experimental.positive_triangle import Triangle
from full import grades as gr
from full import raw_steps as raw
from full import weak_y as w
from full.embedding import bt_standard
from low.native_bt import _prefix, _word, bt_step, show_bt

from .return_cover import example
from .return_rows import Relay


def inspect(b, v, n, out):
    s = v.stop
    r = v.copies
    C = tuple((k, ()) for k in v.head) + (v.D,)

    def tail(base):
        return v.tail(base) + (((base[s - 1], v.D),) if s else ())

    def pay(x, base):
        return v.amount(x, base[-1])

    def follow(f, i, x, t):
        j = len(t) - 1
        ell = 0
        for c in f[i + 1 :]:
            x += 1
            if j < r:
                expected = v.first(x)
                j += 1
                t = t + (x,)
            else:
                expected = pay(x, t) + tail(t)
                ell += 1
                j = s
                t = t[:s] + (x,)
            if c != expected:
                assert c < expected, (v, x, t, c, expected, show_bt(b)[:420])
                if j == s:
                    ell -= 1
                break
        return ell

    def walk(f, t0, layer):
        stack = list(t0)
        for i, c in enumerate(f):
            x = len(stack)
            P = ()
            hits = []
            for l0, (p, h) in enumerate(c):
                P = o.add(P, gr.key(h, x))
                out["slots"] += 1
                assert P <= C
                t, ell = stack[p]
                if len(t) == r + 1:
                    V = tuple(gr.key(a, x) for b0, a in pay(x, t))
                    assert P <= V, (x, p, t, P, V, c)
                    out["at_r"] += 1
                    if P == V:
                        out["v"] += 1
                        R = tail(t)
                        assert c[l0 + 1 :] <= R, (x, p, t, c[l0 + 1 :], R)
                        if c[l0 + 1 :] == R:
                            hits.append((l0, p, t))
                        elif c[l0 + 1 :]:
                            out["below"] += 1
            root = c[-1][0] if P == C else -1
            t = (stack[root][0] if root >= 0 else ()) + (x,)
            level = len(t) - 1
            assert level <= r
            e = follow(f, i, x, t) if level >= s else None
            if e is not None:
                assert e <= n
            if level > s:
                assert e <= stack[root][1]
                out["full"] += 1
                if any(k != root for k, h in c):
                    out["indirect"] += 1
            for k, p, oldbase in hits:
                assert t == oldbase[:s] + (x,) and e < stack[p][1], (
                    x,
                    p,
                    t,
                    e,
                    stack[p],
                    v,
                    show_bt(b)[:300],
                )
                out["reset"] += 1
                if layer:
                    out["inner"] += 1
                if any(k1 != p for k1, h in c[: k + 1]):
                    out["transfer"] += 1
                if any(y != p - r + j for j, y in enumerate(oldbase)):
                    out["dispersed"] += 1
            stack.append((t, e))
            for _, (_, a) in c:
                if a:
                    walk(a, stack, layer + 1)

    walk(gr.encode(b, check=False), (), 0)


def audit(N=600, seed=713, D=4, width=3, nn=4):
    rng = Random(seed)
    out = Counter()
    T = perf_counter()
    for j in range(N):
        v = example(rng, D, width, nn)
        n = rng.randint(1, 5)
        b = v.bt()
        assert bt_standard(b)
        b = bt_step(b, n)
        assert b == gr.decode(v.branch(n))
        for t in range(44):
            if not b:
                break
            try:
                inspect(b, v, n, out)
            except:
                print("FAIL", v, n, t, show_bt(b)[:700], flush=True)
                raise
            out["states"] += 1
            b = bt_step(b, rng.choice((0, 0, 0, 1, 1, 2, 3)))
            L = len(tuple(_word(b)))
            if L > 3200:
                break
            if L > 400 or (L > 8 and rng.random() < 0.075):
                b = _prefix(b, rng.randrange(1, L))
        if j % 220 == 219:
            print(j + 1, out, round(perf_counter() - T, 1), flush=True)
    print("DONE", out, round(perf_counter() - T, 1), flush=True)


def check_pair(v, use_default=False):
    y, b = v.y(), v.bt()
    assert w.standard(y) and bt_standard(b)
    assert Relay.read(False, y) == Relay.read(True, b) == v
    assert Triangle(v.table()).form() == v.form()
    if use_default:
        from convert import pair

        assert pair("y", y, roundtrip=True)[1] == b
        assert pair("bt", b, roundtrip=True)[0] == y
    for n in (0, 1, 2, 4):
        a = v.branch(n)
        assert gr.step(v.form(), n) == a and gr.decode(a) == bt_step(b, n)
        if n and v.limit is not None:
            z = v.repeat(n)
            assert raw.step(v.table(), n) == z.table()
            assert a < z.form() <= v.branch(n + 1)
            assert (z.form() == v.branch(n + 1)) == (v.limit == 0)
    return y, b


def ends(N=360, seed=1780, D=4, width=3, nn=4, default=0):
    rng = Random(seed)
    st = Counter()
    pairs = {}
    for j in range(N):
        v = example(rng, D, width, nn)
        last, tail = v.groups[-1]
        lim = tail[-1] if last == v.stop else v.d + 1
        for e in (None,) + tuple(range(lim)):
            t = Relay(v.levels, v.groups, v.stop, e)
            y, b = check_pair(t, default and j % default == 0)
            assert pairs.setdefault(y, b) == b
            st["normal" if e is None else "limit"] += 1
            st["cross"] += int(last > v.stop)
    a = [pairs[y] for y in sorted(pairs)]
    assert all(x < y for x, y in zip(a, a[1:]))
    st["distinct"] = len(a)
    return st


if __name__ == "__main__":
    op, *args = argv[1:]
    fn = {"audit": audit, "ends": ends}[op]
    out = fn(*map(int, args))
    if out:
        print(out)
