"""末个开口的真支、组合式和原生标准代表核对。"""

from __future__ import annotations

from collections import Counter
from random import Random

from convert import pair
from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step

from .root_material import Packet, Shelf, read, thin
from .root_packets import gr


def check(q, st):
    y, b = q.y(), q.bt()
    assert w.standard(y) and bt_standard(b)
    assert normalize(q.raw(), shortcuts=False) == y
    assert Packet.read_y(y) == q == Packet.read_form(gr.encode(b))
    assert pair("y", y, roundtrip=True)[1] == b
    assert pair("bt", b, roundtrip=True)[0] == y
    st["points"] += 1


def onset(d, m, t, st):
    shelf = Shelf(d, m)
    q = shelf.anchor()
    check(q, st)
    y0 = q.raw()
    b0 = q.bt()
    v = ((), ())
    prev = ()
    for i in range(t):
        y = w.step(y0, i, check=False)
        if i:
            assert y == shelf.raw(prev)
            assert bt_step(b0, i) == shelf.B(bt_step(b0, i - 1))
        else:
            assert y == shelf.raw((1,))
        v = shelf.B(v)
        assert bt_step(b0, i) < v < bt_step(b0, i + 1)
        prev = y
        if m:
            assert normalize(y) == w.step(q.y(), i)
            assert pair("y", normalize(y), roundtrip=True)[1] == v
            assert pair("bt", v, roundtrip=True)[0] == normalize(y)
        st["raw"] += 1


def filling(d, m, rng, st):
    h = Shelf(d, m)
    z = rng.choice(
        [
            (),
            (1,),
            (1, 1),
            (1, 2),
            (1, 3),
            (1, 2, 3),
            Packet(d, m).y(),
            Packet(d, m, 1).y(),
            Packet(d, m, 3).y(),
        ]
    )
    b = pair("y", z)[1]
    for _ in range(rng.randrange(1, 4)):
        t = thin(z)
        if not t:
            assert h.build(False, z) == Packet(d, m, 1).y()
        z = h.build(False, z)
        b = h.build(True, b)

        assert read(True, b, d)[0] == read(False, z, d)[0] == h
        assert pair("y", z, roundtrip=True)[1] == b
        assert pair("bt", b, roundtrip=True)[0] == z
        st["installed"] += 1


def run(d, mx=4, seed=601):
    rng = Random(seed)
    st = Counter()
    for m in range(mx + 1):
        onset(d, m, 5, st)
        if not m:
            continue
        for l in range(1, 6):
            check(Packet(d, m, l), st)
        for ex in (Packet(d, m, 1, True), Packet(d, 1, 0, True)):
            check(ex, st)
            for i in range(4):
                v = ex.repetition(i)
                assert bt_step(ex.bt(), i) == v.bt()
                y = w.step(ex.y(), i)
                if ex.leaves:
                    assert y == v.y()
                else:
                    assert v.y() < y < v.positive().y() < Packet(d, i + 2).y()
                st["limits"] += 1
        for _ in range(10):
            filling(d, m, rng, st)
    print(d, st)


if __name__ == "__main__":
    import sys

    run(*map(int, sys.argv[1:]))
