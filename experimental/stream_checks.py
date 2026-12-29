"""将按原子取支的判据与完整的原生展开直接比较。"""

from collections import Counter
from itertools import islice
from random import Random

from full.embedding import LIMIT
from low.native_bt import _prefix, _word, bt_step, parse_bt, reachable, show_bt
from low.stream_bt import Prefix, children, reachable_stream

from .domain_checks import extend


def check(t, st, n=6, choice=True):
    assert reachable_stream(LIMIT, t)
    assert reachable(LIMIT, t)
    st["standard"] += 1
    if len(t) and t[-1]:
        w = tuple(_word(t))
        p = Prefix()
        for a in w[:-1]:
            p.take(a)
        b = bt_step(t, n)
        words = tuple(_word(b))
        assert words[: len(w) - 1] == w[:-1]
        real = words[len(w) - 1 :]
        here = tuple(islice(p.lower(w[-1]), len(real)))
        assert here == real, (t, here, real)
        st["lower"] += 1
        st["atoms"] += len(here)
        st["largest"] = max(st["largest"], len(w))
    if choice:
        valid = set(children(LIMIT, t))
        ex = set(extend(t)) | {t + ((),)}
        assert valid <= ex, (t, valid - ex)
        for v in ex:
            ok = reachable(LIMIT, v)
            assert ok == reachable_stream(LIMIT, v) == (v in valid), (t, v, ok, valid)
            st["child"] += 1
            st["rejected"] += int(not ok)


def short(max_size=8, start="∅", check_choices=1):
    st = Counter()

    def trace(t, m):
        check(t, st, choice=check_choices)
        if m < max_size:
            for u in children(LIMIT, t):
                trace(u, m + 1)

    a = parse_bt(start)
    trace(a, len(tuple(_word(a))))
    print(st)
    return st


def long(size=1000, seed=108, limit=115):
    st = Counter()
    rng = Random(seed)
    t = LIMIT
    for i in range(size):
        w = tuple(_word(t))
        if len(w) > limit:
            t = _prefix(t, rng.randrange(limit // 2, limit))
        if len(w) < 3 or i % 25 == 0:
            t = LIMIT
        if i % 5 == 4:
            for _ in range(rng.randrange(8)):
                u = list(children(LIMIT, t))
                if not u:
                    break
                t = rng.choice(u)
        else:
            t = bt_step(t, rng.randrange(7))
            if len(tuple(_word(t))) > limit:
                t = _prefix(t, rng.randrange(limit // 2, limit))
        check(t, st, n=rng.randrange(2, 9), choice=False)
        if not t:
            continue
        for j in range(3):
            u = rng.choice(list(extend(t)))
            ok = reachable(LIMIT, u)
            assert ok == reachable_stream(LIMIT, u), (show_bt(u), ok)
            st["child"] += 1
            st["rejected"] += int(not ok)
    print(st)
    return st


if __name__ == "__main__":
    import sys

    m, *args = sys.argv[1:]
    (short if m == "short" else long)(*(int(a) if a.isdigit() else a for a in args))
