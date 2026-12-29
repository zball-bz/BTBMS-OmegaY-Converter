"""对照原生、逐级移动和空档压缩。次数小的例子两端全部展开。"""

from __future__ import annotations

from collections import Counter
from itertools import chain
from random import Random

from full import grades as gr
from full import weak_y as w
from full.embedding import LIMIT
from low.native_bt import _word, parse_bt, show_bt
from low.stream_bt import children

from . import grade_gap as gap
from . import graded_letters as g
from .high_slice_checks import cases


def compare(y, b, st):
    forms = gr.encode(b)
    compressed = gap.format_bt(forms)
    assert gap.parse_bt(compressed) == forms == gap.parse_bt(show_bt(b))
    p, q = {}, {}
    assert gap.predict(y, check=False, info=p) == forms
    assert gap.invert(forms, check=False, info=q) == y
    st["input"] += 1
    st["packed Y"] += bool(p["gaps"])
    st["packed BT"] += bool(q["gaps"])
    st["extra attempts"] += q["attempts"] - 1
    st["max atoms"] = max(st["max atoms"], sum(1 for _ in _word(b)))
    st["max length"] = max(st["max length"], len(y))
    v = gap.y_levels(w.encode(y))
    e = gap.b_levels(forms)
    st["max level"] = max(st["max level"], max(e))
    return v, e, forms


def stretch(y, st, delta=1, only=0):
    b = g.predict(y)
    dy, db, form = compare(y, b, st)
    holes = [k for k in range(2, max(dy)) if k not in dy]
    for k in holes[: only or None]:
        fn = lambda i: i + delta * (i >= k)
        table = gap.move_y(w.encode(y), fn)
        target = w.decode(table, check=True)
        expected = gap.move_bt(form, fn)
        assert w.encode(target) == table
        bt = g.predict(target)
        assert expected == gr.encode(bt) and g.invert(bt) == target, (
            k,
            y,
            target,
            gap.format_bt(form),
            gap.format_bt(expected),
            show_bt(bt),
        )
        st["stretch"] += 1
        st["pure at gap"] += int(k in db)
    for k in db - dy:
        if k + 1 not in dy:
            st["extra"] += 1


def y_cases(d=8, count=60, seed=230, width=8, delta=1, only=0):
    st = Counter()
    for y in cases(d, width, count, seed, False):
        try:
            stretch(y, st, delta, only)
        except Exception:
            print("FAIL", y, flush=True)
            raise
    return st


def raw(d, n, seed, atoms):
    rng = Random(seed)
    t = parse_bt("(0)(1^" + "(2,2)" * d + ")")
    for i in range(n):
        u = t
        for _ in range(rng.randint(1, atoms)):
            choices = tuple(w for w in children(LIMIT, u) if w < LIMIT)
            if not choices:
                break
            u = rng.choice(
                choices[: (len(choices) + 2) // 2] if rng.random() < 0.38 else choices
            )
        yield u


def bt_cases(d=2, count=300, seed=81, atoms=12, extra=4):
    st = Counter()
    rng = Random(seed)
    for b in raw(d, count, seed, atoms):
        z = gr.encode(b)
        f = {0: 0}
        for k in sorted(gap.b_levels(z) - {0}):
            f[k] = max(f.values()) + rng.choice((1, 1, 2, extra, extra + 1))
        t = gap.move_bt(z, f.__getitem__)
        try:
            v = gr.decode(t, check=True)
            y = g.invert(v)
            assert g.predict(y) == v
            dy, db, _ = compare(y, v, st)
            st["new nonlocal"] += int(
                any(k + 1 not in db and k - 1 not in db for k in dy - db)
            )
        except Exception:
            print("FAIL", show_bt(b), f, gap.format_bt(t), flush=True)
            raise
    return st


def deep(spread=8):
    st = Counter()
    samples = [
        "(0)(1^(2,2)(2,1),1^(2))(2^(3,2))",
        "(0)(1^(2,2))(2^(3,3))(3,2^(4,1,1)(4))",
        "(0)(1^(2,2))(2,2,2)(1^(4,1),1,1)(4^(5,1),4,1)",
        "(0)(1^(2,2)(2,2)(2,1^(5,1),1))(2^(3,3)(3,1),2,2)(3^(4,4)(4,3^(6,6)(6,3)),3^(4,2))",
    ]
    from .graded_bell import pair
    from .graded_repeated_return import Return

    for b in chain(
        map(parse_bt, samples),
        (pair(ns)[1] for ns in ((1, 1), (3, 2, 1), (2, 2, 1), (4, 1))),
        (
            Return(3, 2, k, 1, v, n).bt()
            for k, n, v in [(2, 2, -1), (3, 1, 1), (1, 3, 2)]
        ),
    ):
        y = g.invert(b)
        compare(y, b, st)
        t = gap.move_bt(gr.encode(b), lambda k: k + spread if k else 0)
        print("compressed", gap.format_bt(t)[:88], flush=True)
        u = gap.invert(t)
        assert gap.predict(u) == t
        st["large"] += 1
        if spread < 10:
            a = gr.decode(t)
            assert g.invert(a) == u and g.predict(u) == a
    return st


if __name__ == "__main__":
    import sys

    cmd, *args = sys.argv[1:]
    print({"y": y_cases, "bt": bt_cases, "deep": deep}[cmd](*map(int, args)))
