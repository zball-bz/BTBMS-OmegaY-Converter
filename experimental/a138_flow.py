"""从两类共用 μ 的上父及继承 K 的实际 BT 列抽取混合样本。"""

from .alias138 import *
from full.embedding import bt_standard
from low.native_bt import _word, _prefix, bt_step, show_bt
from random import Random
from collections import Counter


def fee(x, z, q):
    return ((q, (bare(z, x),)),)


def corpus(n, seed):
    rng = Random(seed)
    for z0 in range(n):
        prefix = ((),)
        x = 0
        if z0 % 3 == 1:
            prefix += (K(0, 1), bare(0, 0, 0))
            x = 2
        elif z0 % 3 == 2:
            prefix += (K(0, 1) + bare(0), bare(1, 1, 0))
            x = 2
        a = prefix + (K(x, x + 1) + bare(x),)
        if not bt_standard(a):
            continue
        hosts = [x + 1]
        for j in range(rng.randint(3, 10)):
            q = len(a)
            u = hosts[-1] if rng.randrange(3) else rng.choice(hosts)
            v = rng.choice([p for p in hosts if p <= u])
            row = rng.choice(
                (
                    bare(u) + K(x, q) + bare(x),
                    bare(u, v) + K(x, q) + bare(x),
                    fee(x, q, u) + bare(x),
                    bare(u) + fee(x, q, v) + bare(x),
                    bare(u, u) + K(x, q) + bare(x),
                    fee(x, q, u),
                    bare(u, v, x),
                    bare(u, v),
                    bare(u) + K(x, q),
                    bare(u),
                    bare(u, u, x),
                    bare(u) + fee(x, q, v),
                    bare(u, v, x, x),
                    bare(u) + K(x, q) + bare(x),
                )
            )
            b = a + (row,)
            if not bt_standard(b):
                continue
            yield b
            a = b
            hosts.append(q)
            if rng.randrange(4) == 0:
                for extra in (K(q, q + 1) + bare(q), K(q, q + 1), bare(q, q, q, q)):
                    if bt_standard(a + (extra,)):
                        a += (extra,)
                        yield a
                        hosts.append(q + 1)
                        break
        for _ in range(rng.randint(1, 4)):
            a = bt_step(a, rng.randrange(1, 3))
            if len(tuple(_word(a))) > 72:
                a = _prefix(a, rng.randrange(23, 61))
            if len(a) < 3:
                break
            yield a


def trial(n=1400, seed=945):
    d = {}
    c = Counter()
    for v in corpus(n, seed):
        if not ep.fe.is_epsilon(v):
            continue
        for b in dc.encode(True, v):
            if not op.FB <= b <= B1:
                continue
            h = s.rename(True, b, {e: s.epsilon(True, i) for i, e in enumerate(s.leaves(True, b))})
            if h in d:
                continue
            try:
                y = translate(h, True)
                assert translate(y) == h
            except:
                print("FAIL", show_bt(v), h, flush=True)
                raise
            d[h] = y
            c["self"] += s.stable(True, dc.tree(True, h).head)
            c["n"] += 1
            c["leaves"] += bool(s.leaves(True, h))
    assert [d[t] for t in sorted(d)] == sorted(set(d.values()))
    return c


if __name__ == "__main__":
    print(trial())
