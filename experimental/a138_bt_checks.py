"""从真实 BT 正支和随机低支独立采样，核对换算。"""

from collections import Counter
from random import Random
from .alias138 import *
from low.native_bt import bt_step, _prefix, _word
from full import template_y_weak_epsilon as ep


def samples(N, seed):
    rng = Random(seed)
    top = dc.decode(True, (B1,))
    for _ in range(N):
        a = bt_step(top, rng.randrange(1, 5))
        for k in range(rng.randrange(3, 15)):
            yield a
            t = len(tuple(_word(a)))
            if t > 100:
                cut = rng.randrange(10, min(96, t))
                a = _prefix(a, cut)
            if len(a) < 2:
                break
            b = bt_step(a, rng.randrange(1, 4))
            if len(tuple(_word(b))) > 130:
                b = _prefix(b, rng.randrange(10, 76))
            if len(b) < 2:
                break
            a = b


def check(N=120, seed=176):
    c = Counter()
    old = {}
    for t in samples(N, seed):
        if len(t) < 2 or not ep.fe.is_epsilon(t):
            continue
        for z in dc.encode(True, t, check=False):
            h = dc.tree(True, z).head
            if h >= B1 or h < op.FB:
                continue
            h = s.rename(True, h, {e: s.epsilon(True, i) for i, e in enumerate(s.leaves(True, h))})
            if h in old:
                continue
            try:
                d = translate(h, True)
            except Exception:
                print("failBT", h, flush=True)
                raise
            assert translate(d, False) == h, (d, h)
            old[h] = d
            c["new"] += 1
            c["self"] += s.stable(True, h)
            c["max"] += max(len(q) for q in h) >= 5
            c["leaves"] += bool(s.leaves(True, h))
    assert [old[b] for b in sorted(old)] == sorted(set(old.values()))
    return c


if __name__ == "__main__":
    print(check())
