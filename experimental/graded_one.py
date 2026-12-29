"""复核公用的第一次一裸转父与高段返回上界。"""

from collections import Counter, namedtuple
from sys import argv

from experimental import graded_preledger as pre
from experimental import graded_static as ph
from experimental import pulse_caps as p
from low.native_bt import _key, _word, show_bt

Node = namedtuple("Node", "raw forest i q first p tail active")


def high(v):
    z = p._high(v.forest, v.i + 1, v.q, p.SINGLE, v.q - v.i)
    return _key(v.forest[v.i + 1 : z], v.q)


def each(t, S=()):
    for i, u in enumerate(t):
        q = len(S)
        k = int(bool(u) and not u[0][1])
        raw = u[k:]
        x = Node(
            u,
            t,
            i,
            q,
            u[0][0] if u else 0,
            raw[0][0] if raw else None,
            _key((raw,), q)[0],
            not q
            or len(u) > k
            and any(h or j >= 2 for j, (_, h) in enumerate(u))
            and S[raw[0][0]].active,
        )
        if k and raw and raw[0][0] < u[0][0]:
            r = S[u[0][0]]
            while r.p != x.p:
                if r.p is None or r.p < x.p:
                    raise ValueError(("path", q, r.p, x.p, show_bt(t)))
                r = S[r.p]
            yield x, r
        for a, b in u:
            if b:
                yield from each(b, S + (x,))
        S += (x,)


def inspect(u, st, name):
    for x, r in each(u):
        if not x.active:
            continue
        st["edges"] += 1
        if r.q != x.first:
            st["indirect"] += 1
        if x.forest is not r.forest:
            st["internal"] += 1
        if x.tail > r.tail:
            raise ValueError(("tail", x.q, r.q, show_bt((x.raw,)), show_bt((r.raw,))))
        if x.tail == r.tail:
            st["eq"] += 1
            if r.q != x.first:
                st["eq indirect"] += 1
            if x.forest is not r.forest:
                st["eq internal"] += 1
            X = high(x)
            R = high(r)
            if X:
                st["high"] += 1
            if X > R:
                raise ValueError(("upper", name, r.q, x.q, show_bt(u), x.tail, X, R))


def audit(d=1, n=100, seed=418, mode=0, limit=100):
    st = Counter()
    for t in pre.cases(d, n, seed, mode):
        if not all(t[1:]) or len(tuple(_word(t))) > limit:
            continue
        try:
            inspect(t, st, "origin")
            b = ph.wave(t, None, False)
            inspect(b, st, "top")
            u = ph.post(b, False)
            inspect(u, st, "post")
        except Exception:
            print("failed", show_bt(t), flush=True)
            raise
        st["terms"] += 1

    return st


if __name__ == "__main__":
    print(audit(*map(int, argv[1:])))
