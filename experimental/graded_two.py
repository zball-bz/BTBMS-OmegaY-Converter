"""两裸后转父与等余列的整个公用高段。见 graded_two.md。"""

from collections import Counter

from low.native_bt import _key, _word, show_bt

from . import graded_preledger as pre
from . import graded_static as ph
from . import pulse_caps as pc
from .graded_credit_paths import Entry, response


def high(level, base, index):
    j = pc._high(level, index + 1, base + index, pc.SINGLE, base)
    return _key(level[index + 1 : j], base + index)


def inspect(T, st, old=(), frames=(), chains=()):
    base = len(old)
    for i, c in enumerate(T):
        z = base + i
        r = ph.g.data(c, z)
        amount = tuple(pc.weights(c, z))
        chains = ph.append(chains, c) if z else ph.names.ROOT
        if chains[z] and len(c) > 2 and amount[1] == pc.BASE and c[2][0] < c[1][0]:
            p, m = c[1][0], c[2][0]
            prev, k = response(old, p, m, pc.BASE)
            assert r[2:] <= prev.row[k:]
            st["two"] += 1
            if r[2:] == prev.row[k:]:
                q = prev.u
                R, b, j = frames[q]
                assert chains[q] is not None and q in chains[z][:-1]
                st["same"] += 1
                if q != p:
                    st["indirect"] += 1
                if R is not T:
                    st["inner"] += 1
                V = high(T, base, i)
                A = high(R, b, j)
                if V:
                    st["continuation"] += 1
                if not V < A:
                    raise ValueError(("overshoot", q, z, r, A, V))
        old += (Entry(z, None, r, amount, {}),)
        frames += ((T, base, i),)
        for _, h in c:
            if h:
                inspect(h, st, old, frames, chains)


def audit(d=2, n=200, seed=451, mode=0, limit=90, after=400):
    st = [Counter() for _ in range(4)]
    seen = set()
    for t in pre.cases(d, n, seed, mode):
        if t in seen or not all(t[1:]) or len(tuple(_word(t))) > limit:
            continue
        seen.add(t)
        try:
            v = ph.wave(t, None, False)
            p = ph.post(v)
            if len(tuple(_word(p))) > after:
                continue
            q = ((),) + ph.low(p[1:])
            for k, u in enumerate((t, v, p, q)):
                inspect(u, st[k])
                st[k]["cases"] += 1
        except Exception:
            print("FAIL", k, show_bt(t), show_bt(u), flush=True)
            raise
    return tuple(map(dict, st))


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))
