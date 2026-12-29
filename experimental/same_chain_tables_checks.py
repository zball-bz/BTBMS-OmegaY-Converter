"""在每一枚重复的最高联系人后另放直接表，检查同胞、余费与上下两侧写法。"""

from collections import Counter
from random import Random

from experimental import lifted_checks as probe
from experimental import lifted_shelf as ls
from experimental import same_chain_tables as st
from full.normal_y import normalize


def samples(rng, count, d, a):
    pool = [z.rows for z in probe.inputs(rng, count, d, a) if z.rows[-1:] != (ls.leaf,)]
    inner = [x for x in pool if st.dt.valid(x, (0,))]
    if not inner:
        return
    for i in range(count):
        h = rng.choice(pool)
        smaller = [x for x in inner if x <= h]
        if not smaller:
            continue
        u = rng.randint(1, 4)
        yield (
            (h,)
            + tuple(sorted([rng.choice(smaller) for _ in range(u)], reverse=True))
            + ((),) * rng.randint(0, 2)
        )


def test(count=70, m=2, steps=11, seed=14137):
    rng = Random(seed)
    s = Counter()
    for d in range(m + 1):
        for a in range(d + 1):
            seen = {}
            for rows in samples(rng, count, d, a):
                try:
                    r = st.Tables(d, a, rows[:-1], rows[-1])
                except ValueError:
                    s["filtered"] += 1
                    continue
                y = r.y()
                b = r.bt()
                assert st.translate(y) == b and st.translate(b, True) == y
                assert normalize(r.raw()) == y
                seen[y] = b
                s["terms"] += 1
                s["last_nonempty"] += int(bool(r.tail))
                s["inner"] += int(any(t for h in rows[1:] for v, t in h))
                s["maxlen"] = max(s["maxlen"], len(y))
                s["tables"] += sum(bool(h) for h in rows)
                n = rng.randint(0, 2)
                f = r.branch(n)
                for j in range(steps):
                    if not f.y:
                        break
                    k = (
                        rng.choice((0, 0, 0, 1, 1, 2))
                        if len(f.real()) < 40 and max(f.real()) < 10**6
                        else 0
                    )
                    check = j <= 1 or s["terms"] % 13 == 0
                    f, kind = f.move(k, check=check)
                    s["moves"] += 1
                    s[kind] += 1
                    s["full"] += int(check)
            assert [seen[y] for y in sorted(seen)] == sorted(set(seen.values()))
    print(dict(s), flush=True)


if __name__ == "__main__":
    import sys

    test(*map(int, sys.argv[1:]))
