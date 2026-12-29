"""零档两枚外名。逐次打开闭材料、真正下降、区间提取和物理插入。"""

from __future__ import annotations

from collections import Counter
from random import Random

from full import ordinal_y as oy
from full import weak_y as y
from full.closed_fees import Shared as F
from full.normal_y import normalize
from low.native_bt import _word, bt_step

from . import p2_price as p
from .pocket_insert import Replay, local, one


def points(n=6):
    report = Counter()
    for k in range(n):
        Y = F.orbit(False, 0, k)
        B = F.orbit(True, 0, k)
        assert y.step(F.root(False, 0), k) == Y
        assert y.step(p.critical(0), k, check=False) == p.repeat(0, k)
        assert normalize(p.repeat(0, k), shortcuts=False) == Y
        assert p.bound(0) == F.root(True, 0)
        assert bt_step(p.bound(0), k) < B < bt_step(p.bound(0), k + 1)
        assert bt_step(p.bound(0), k + 1) == p.entry(0, bt_step(p.bound(0), k))
        for bt, z in ((False, Y), (True, B)):
            mat, exact = F.floor(bt, 0, z)
            assert exact and F.build(bt, 0, mat) == z
        report["points"] += 1
    return report


def insert(total=150):
    report = Counter()
    r = Random(5139)
    for _ in range(total):
        t = r.choice([(1,), (1, 1), (1, 2), (1, 2, 5), (1, 2, 4, 1)])
        state = Replay.shared(0, t, 3)
        state.allocate(4)
        state.fire(1, 4, one(1, 1))
        if r.randrange(2):
            state.add(7, (0,) * (len(t) - 1))
            state.fire(7)
            state.fire(4, 10, one(4, 1))
            report["before"] += 1
        else:
            state.fire(7)
            state.fire(4, 7, one(4, 1))
            q = r.choice([i for i in state.bags if i > 4])
            state.add(q, (0,) * (len(t) - 1))
            report["after"] += 1
        state.close(r.choice([i for i in state.plain() if i < state.marker]))
        report["length"] = max(report["length"], len(state.y))
        for i in state.bags:
            assert local(state.es, i)[0][1] < i
            report["kept"] += 1
    return report


def intervals(total=180):
    report = Counter()
    rng = Random(442)
    for bt in (False, True):
        step = bt_step if bt else y.step
        start = F.root(bt, 0)
        lo = F.build(bt, 0, ())
        for _ in range(total):
            term = step(start, rng.randint(1, 5))
            for i in range(20):
                if not term:
                    break
                val = F.build(bt, 0, term)
                a, e = F.floor(bt, 0, val)
                assert e and a == term
                if not bt:
                    assert normalize(p.raw(0, oy.thin(term))) == val
                else:
                    assert p.entry(0, term) == val
                report["bt" if bt else "y"] += 1
                if term >= lo:
                    a, e = F.floor(bt, 0, term)
                    report["interior"] += int(not e)
                size = len(tuple(_word(term))) if bt else len(term)
                if size > 60 or (not bt and max(term) > 5000):
                    break
                term = step(term, rng.choice((0, 0, 0, 1, 1, 2, 3)))
    return report


def audit(total=100):
    report = points()
    report.update(insert(total))
    report.update(intervals(total))
    report.update(p.sample(0, total))
    report.update(p.stress(0, total))
    return report


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))
