"""直接从实际标准项出发，检查整项双向换算、字典序及真支。"""

from collections import Counter
from random import Random
from low.native_bt import _word, _prefix, parse_bt, bt_step, show_bt
from full.weak_y import step
from full.embedding import bt_standard
from .cold_letters import get

from . import cold_letters as a
from .a138_exhaust import terms
from full import template_self as ts
from . import cold_shared
from .cold_letters_audit import build

Y = (1, 3, 8, 9)
B = parse_bt("(0)(1^(2,1),1^(2))(2^(3,1),2^(3))(3)")


def samples(rng, n):
    for _ in range(n):
        y = step(Y, rng.randint(1, 6))
        for j in range(rng.randint(2, 10)):
            if len(y) < 3:
                break
            y = step(y, rng.randint(1, 3))
            if len(y) > 35 or rng.randrange(5) == 0:
                y = y[: rng.randint(3, min(30, len(y)))] if len(y) >= 3 else y
            yield False, y
        b = bt_step(B, rng.randint(1, 6))
        for j in range(rng.randint(2, 9)):
            if len(b) < 2:
                break
            b = bt_step(b, rng.randint(1, 3))
            if len(tuple(_word(b))) > 65:
                b = _prefix(b, rng.randint(16, 61))
            yield True, b


def native(n=2000, seed=3389):
    seen = {}
    c = Counter()
    for bt, v in samples(Random(seed), n):
        v0 = tuple(v)
        try:
            t = get(bt).value(v0)
            assert get(not bt).value(t) == v0
        except:
            print("FAIL", bt, show_bt(v0) if bt else v0, flush=True)
            raise
        y, b = (t, v0) if bt else (v0, t)
        if y not in seen:
            assert bt_standard(b)
            seen[y] = b
            c["bt" if bt else "y"] += 1
    assert [seen[y] for y in sorted(seen)] == sorted(set(seen.values()))
    return c


def suffix(n=4, cut=22):
    base = (4, 9, 22)
    c = Counter()
    last = None
    for y in terms(base, n):
        if y >= a.Y:
            break
        if y[3] > cut:
            break
        c["all"] += 1
        if not ts.stable(False, y):
            continue
        v = ts.rename(
            False,
            y,
            {t: ts.epsilon(False, i) for i, t in enumerate(ts.leaves(False, y))},
        )
        b = a.translate(v)
        assert a.translate(b, True) == v
        c["self"] += 1
        if not ts.leaves(False, y):
            if last and last[0] >= b:
                raise ValueError(("order", last, (b, y)))
            last = (b, y)
            c["without-parameters"] += 1
    return c


def nested(n=60, seed=98609):
    seen = {}
    c = Counter()
    for b in build(Random(seed), n):
        if b in seen:
            continue
        y = a.invert(b)
        assert a.predict(y) == b
        if len(y) <= 65:
            assert cold_shared.predict(y) == b
            c["other-route"] += 1
        c["max"] = max(c["max"], len(y))
        seen[b] = y
        c["BT"] += 1
    assert [seen[t] for t in sorted(seen)] == sorted(set(seen.values()))
    return c


def cases():
    assert a.predict(Y) == B
    assert a.invert(B) == Y
    for n in range(1, 13):
        x = step(Y, n)
        assert a.predict(x) == bt_step(B, n - 1)
    for y, formula in [
        ((1, 3, 8, 7, 16), "(0)(1^(2,1),1^(2))(2^(3,1),2,1^(3))"),
        (
            (1, 3, 8, 8, 7, 16, 15),
            "(0)(1^(2,1),1^(2))(2^(3,1),2^(3))(2^(4,1),2,1^(4))(4^(5,1),4,4,1)",
        ),
        (
            (1, 3, 8, 8, 7, 16, 16, 15),
            "(0)(1^(2,1),1^(2))(2^(3,1),2^(3))(2^(4,1),2,2,1)",
        ),
    ]:
        b = parse_bt(formula)
        assert a.predict(y) == b and a.invert(b) == y
    return True


if __name__ == "__main__":
    import sys

    cmd = sys.argv[1:] or ["cases"]
    print(
        dict(native=native, cases=cases, nested=nested, suffix=suffix)[cmd[0]](
            *map(int, cmd[1:])
        )
    )
