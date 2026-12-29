"""直接从实际标准项出发，检查整项双向换算、字典序及真支。"""

from collections import Counter
from random import Random
from low.native_bt import _word, _prefix, parse_bt, bt_step, show_bt
from full.weak_y import step
from full.embedding import bt_standard
from .span import get

Y = (1, 3, 6)
B = parse_bt("(0)(1^(2,1),1)(2^(3,1),2)")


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


def trial(n=380, seed=856):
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


if __name__ == "__main__":
    print(trial())
