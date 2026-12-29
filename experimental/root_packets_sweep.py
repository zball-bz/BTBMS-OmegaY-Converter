import sys
from collections import Counter
from random import Random

from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import _word

from .root_packets import Packet
from .root_packets_cover import start


def sweep(d, n, B=619):
    rng = Random(B)
    st = Counter()
    for m in range(1, 6):
        for l in range(1, 6):
            q = Packet(d, m, l)
            assert (
                bt_standard(q.bt())
                and normalize(q.raw()) == q.y()
                and w.standard(q.y())
            )
            st["standard"] += 1
    for t in range(n):
        q = Packet(d, rng.randrange(1, 4), rng.randrange(1, 4))
        trace = []
        try:
            j = rng.randrange(4)
            s = start(q, j, check=t < 4)
            for i in range(40):
                if not s.Y:
                    break
                h = len(tuple(_word(s.B)))
                if h > 540:
                    break
                k = (
                    rng.choice((0, 0, 0, 0, 0, 1, 1, 2))
                    if h < 260 and len(s.Y) < 47
                    else 0
                )
                trace.append(k)
                cert = t % 55 == 0 and h < 115
                st["steps"] += 1
                st["real"] += cert
                st["pos"] += k > 0
                st["charge"] += s.x in s.U
                st["awake"] += s.x in s.X
                st["max"] = max(st["max"], len(s.loc[-1] or ()))
                b = s.B
                s = s.step(k, check=cert)
                assert s.B < b
        except Exception:
            print("FAIL", q, j, t, trace, flush=True)
            raise
    print(d, st)


if __name__ == "__main__":
    sweep(*map(int, sys.argv[1:]))
