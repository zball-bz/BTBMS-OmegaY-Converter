"""对有保留列的多旧名表做水平统一，核实每一步和最终的父槽读回。"""
from collections import Counter
from random import Random

from low.static_norm import change, check, parents, rows, shortest

TICK = ((),)


def fill(A, count, cap):
    B = []
    front = 2 * count
    for i, c in enumerate(A):
        d = list(c)
        if i < front:
            # 在第 i 个位置以前的所有真正旧名取相同的强度。
            for q in range(0, i - i % 2, 2):
                d[q] = cap
        else:
            bound = ()
            for q in reversed(range(0, front, 2)):
                bound = max(bound, c[q])
                d[q] = bound
        B.append(tuple(d))
    return tuple(B)


def choose_prefix(rng, count):
    g = ()
    while len(g) < count * 2:
        k = len(g)
        if k:
            roots = rng.choices(range(0, k, 2), k=rng.randrange(0, 4))
            col = tuple((q, ()) for q in [k-2] + sorted(roots, reverse=True))
            A = rows(g + (col,))
            if not check(A) or parents(A) != g + (col,):
                continue
        else:
            col = ()
        g += (col, ((k, (20-k,)),))
    return g


def sample(rng, count):
    g = choose_prefix(rng, count)
    old = tuple(range(0, count * 2, 2))
    for j in range(rng.randrange(3, 11)):
        allowed = old + tuple(range(2*count, len(g)))
        for _ in range(12):
            ps = sorted(rng.choices(allowed, k=rng.randrange(1, 4)), reverse=True)
            c = tuple((u, ()) for u in ps)
            if rng.random() < .25:
                c = ((ps[0], (rng.randrange(1, 4),)),) + c[1:]
            A = rows(g+(c,))
            if check(A) and parents(A) == g+(c,):
                g += (c,)
                break
        else:
            g += (g[-1] if j else ((0, ()),),)
    return rows(g)


def verify(reps=2500):
    rng = Random(509147)
    trial = Counter()
    for _ in range(reps):
        n = rng.randrange(2, 6)
        A = sample(rng, n)
        cap = ((5,),)
        B = fill(A, n, cap)
        trial["输入"] += 1
        if parents(A)[:2*n] != parents(B)[:2*n]:
            trial["前缀改变"] += 1
        while True:
            if not check(A) or not check(B) or B != fill(A, n, cap):
                raise AssertionError(("统一", A, B))
            if parents(A)[2*n:] != parents(B)[2*n:]:
                raise AssertionError(("回读", A, B))
            g = shortest(A)
            if g != shortest(B):
                raise AssertionError(("控制", A, B, g, shortest(B)))
            if not g:
                break
            if g[0] < 2*n:
                raise AssertionError(("虚根", A, g))
            tr = []
            A = change(A, g, tr)
            B = change(B, g)
            trial[tr[0][1]] += 1
            if "split" in tr[0]:
                trial["分列"] += 1
    print(dict(trial))


if __name__ == "__main__":
    verify()
