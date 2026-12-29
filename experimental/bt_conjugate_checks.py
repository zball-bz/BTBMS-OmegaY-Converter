"""BT 内部的记录升档与实际 Y 记录重建作独立对照。"""

from __future__ import annotations

from collections import Counter

from full import grade_order_y as r
from full import template_self as s
from low.native_bt import _word, show_bt

from . import bt_conjugate as bc
from . import grade_gap as gp
from . import grade_gap_two as two
from . import graded_letters as g
from . import graded_static as ph
from . import graded_support as su
from .high_slice_checks import cases


def head(d=3, n=50, seed=850, mode=0, cap=108, width=240):
    counts = Counter()
    if mode == 0:
        stream = su.cases(d, n, seed)
    elif mode == 4:
        from . import graded_gate as gate

        stream = (
            g._decode(g.translate(su.canonical(False, h), False, check=False))
            for h in gate.samples(d, n, seed)
        )
    else:
        from .physical_dense import inputs

        stream = (t for _, __, t in inputs(n, d, seed, 2, mode - 1))
    for t in stream:
        if sum(1 for _ in _word(t)) > cap:
            continue
        h = su.canonical(True, g._encode(t))
        if not s.stable(True, h):
            continue
        if sum(1 for _ in _word(ph.inflate(g._decode(h)))) > width:
            continue
        try:
            y = g.translate(h, True, check=False)
            move = lambda t: 2 * t - 1 if t else t
            v = two.letter_move(y, move)
            expected = g.translate(v, False, check=False)
            op = bc.Lift(move)
            out = op.head(h)
            assert out == expected, (
                show_bt(g._decode(out)),
                show_bt(g._decode(expected)),
            )
            assert g.translate(out, True, check=False) == v
            counts.update(op.stats)
            counts["heads"] += 1
        except Exception:
            print("failed", show_bt(g._decode(h)), flush=True)
            raise
    return counts


def test(y, st, inc):
    b = g.predict(y)
    u = gp.expand(tuple(inc))
    z = r.rename(y, u)
    p = bc.apply(b, inc, stats=st)
    assert g.invert(p) == z and g.predict(z) == p, (y, z, show_bt(p), inc)
    st["whole"] += 1


def words(d=6, n=120, width=8, seed=490):
    c = Counter()
    for y in cases(d, width, n, seed, False):
        keys = [i for i in r.slots(r.encode(y)) if i > 1]
        test(y, c, [(k, 1 + k % 2) for k in keys])
    return c


def short(maxlen=3):
    from .record_catalogue import points

    c = Counter()
    for n in range(maxlen + 1):
        for rec in points(n):
            y = r.restore(rec)
            keys = [i for i in r.slots(rec) if i > 1]
            test(y, c, [(k, 1) for k in keys])
            for k in keys:
                test(y, c, [(k, 2)])
    return c


if __name__ == "__main__":
    import sys

    cmd, *args = sys.argv[1:]
    print({"head": head, "words": words, "short": short}[cmd](*map(int, args)))
