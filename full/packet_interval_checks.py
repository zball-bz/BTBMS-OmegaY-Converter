"""由任意一侧的真支独立取样，验证两个夹逼式。"""

from __future__ import annotations

from collections import Counter
from random import Random

from experimental.root_packets import Packet
from experimental.root_powers import limit
from low.native_bt import _prefix, _word, bt_step

from . import packet_intervals as x
from . import weak_y as w


def run(d, n, seed=177):
    rng = Random(seed)
    st = Counter()
    for bt in (False, True):
        step = bt_step if bt else w.step
        a = Packet(d).at(bt)
        c = limit(bt, d)
        seen = set()
        for _ in range(n):
            h = c
            for k in range(rng.randrange(4, 22)):
                h = step(h, rng.randrange(1 if not k else 0, 4))
                if bt:
                    size = len(tuple(_word(h)))
                    if size > 150:
                        h = _prefix(h, rng.randrange(10, 135))
                elif len(h) > 65:
                    h = h[: rng.randrange(7, 65)]
                if h < a:
                    break
                if h in seen:
                    continue
                seen.add(h)
                try:
                    e, b, r = x.locate(bt, d, h, search=False)
                except Exception:
                    print("FAIL", bt, d, h, flush=True)
                    raise
                k = "B" if bt else "Y"
                st[k] += 1
                if b:
                    st[k + "hit"] += 1
                elif r:
                    st[k + "mat"] += 1
                else:
                    st[k + "bare"] += 1
    print(d, st)


if __name__ == "__main__":
    import sys

    run(*map(int, sys.argv[1:]))
