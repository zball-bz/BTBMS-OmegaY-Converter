"""K 各根的真实弱尾及未匹配价格。"""

from __future__ import annotations

from collections import Counter
from random import Random

from full.embedding import bt_standard
from low.native_bt import _prefix, _word, bt_step

from .fork_rows_cover import o
from .root_packets import fee, gr
from .root_powers import build, power


def bound(x, T, d, V, cap, st):
    k = 0
    e = []
    while k < len(T):
        y = x + 1 + k
        if T[k] != ((x, fee(d, y, x)),):
            break
        z = next((j for j in range(k + 1, len(T)) if T[j][0][0] < y), len(T))
        h = T[k + 1 : z]
        assert not h or h[0] == ((y, gr.BARE),)
        body = tuple(() if c == ((y, gr.BARE),) else c for c in h)
        v = gr._move(body, lambda p: p - y - 1)
        assert not e or e[-1] >= v
        assert bt_standard(gr.decode(v))
        e.append(v)
        st["matched"] += 1
        st["weak"] += bool(h)
        k = z
    e = tuple(e)
    assert e <= V
    if e == V:
        return k, cap
    st["earlier"] += 1
    if k == len(T):
        return k, (o.named(0, d),)
    assert T[k][0][0] == x and T[k] < ((x, fee(d, x + 1 + k, x)),)
    k0, H = T[k][0][1]
    t = 0
    if k0 == d and H and len(H[0]) > 1:
        t = H[0][1][0] + 1
        assert t <= x
    st["named"] += bool(t)
    return k, (o.named(t, d),)


def scan(f, d, V, limit, st, anc=(), path=()):
    s = len(anc)
    stack = list(anc)
    for i, row in enumerate(f):
        x = s + i
        z = next(
            (t for t in range(i + 1, len(f)) if not f[t] or f[t][0][0] < x), len(f)
        )
        stack.append(bound(x, f[i + 1 : z], d, V, limit, st))
        W = ()
        for p, h in row:
            W = o.add(W, gr.key(h, x))
            assert W <= (o.named(p, d),)
            n, cap = stack[p]
            y = x if p >= s else path[p]
            if p < y <= p + n:
                st["exempt"] += 1
            else:
                assert W < cap, (W, cap, p, x, row)
                st["bounded"] += 1
            if h[1]:
                scan(h[1], d, V, limit, st, stack, path[:s] + (x,) * (i + 1))


def run(d, N, seed=2027):
    rng = Random(seed)
    st = Counter()
    labels = [(), ((),), ((), ()), ((), ((0, ()),)), power(d, ((),))]
    for _ in range(N):
        V = tuple(sorted(rng.choices(labels, k=rng.randrange(1, 5)), reverse=True))
        E = tuple(gr.encode(z, check=False) for z in V)
        q = build(True, d, V, rng.choice(labels))
        v = bt_step(q, rng.randrange(1, 4)) if rng.randrange(2) else q
        f = gr.encode(q, check=False)
        cap = (gr.key(f[-1][0][1], len(f) - 1), gr.BARE)
        for i in range(48):
            if not v:
                break
            data = gr.encode(v, check=False)
            try:
                scan(data, d, E, cap, st)
            except Exception:
                print("FAILED", d, V, cap, o.disp(data)[:620], flush=True)
                raise
            st["tables"] += 1
            v = bt_step(v, rng.choice([0, 0, 1, 1, 1, 2, 2]))
            w = len(tuple(_word(v)))
            if w > 900:
                break
            if w > 62 or w > 4 and rng.randrange(16) == 0:
                v = _prefix(v, rng.randrange(1, min(w, 120)))
    print(d, st)


if __name__ == "__main__":
    import sys

    run(*map(int, sys.argv[1:]))
