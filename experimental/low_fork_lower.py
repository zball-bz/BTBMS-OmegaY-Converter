"""(1,3,5) 反向证明的两项物理检查。父号从零起。"""
from collections import Counter
from functools import lru_cache
from random import Random

from experimental.low_fork import K, actual, bare, named, op, gr, w
from experimental.m_packets import cap, zero
from low.native_bt import _prefix, _word, bt_step


@lru_cache(None)
def pair_start(p):
    return (((p, K(p+1, p)), (p, bare)), ((p+1, K(p+2, p)),))


@lru_cache(None)
def A(j, p):
    if not j:
        return ()
    return pair_start(p) + A(j-1, p+2)


def physical(f, j, count, stack=()):
    start = len(stack)
    stack = list(stack)
    for pos, col in enumerate(f):
        x = start + pos
        end = pos + 1
        while end < len(f) and f[end] and f[end][0][0] >= x:
            end += 1
        body = f[pos+1:end]
        q = 0
        while q < len(body) and body[q:q+2] == pair_start(x+q):
            q += 2
        length = q//2
        assert length <= j
        assert A(length, x) <= body < A(length+1, x)
        assert body <= A(j, x) + pair_start(x+2*j)[:1]
        key = gr._move(body, lambda p: (0,p) if p<x else (1,p-x))
        count['positions'] += 1
        if start:
            count['inner_positions'] += 1
        node = [None, length, key]
        stack.append(node)
        price = ()
        for idx, (p, h) in enumerate(col):
            assert not h[0]
            price = op.add(price, gr.key(h, x))
            count['slots'] += 1
            assert price <= (named(p), bare)
            gp = stack[p][0]
            if gp is not None:
                assert price <= (named(gp),)
                if price == (named(gp),):
                    assert idx+1 == len(col)
                    assert length < stack[gp][1]
                    count['full_returns'] += 1
                    if idx:
                        count['switched_returns'] += 1
            if price == (named(p), bare):
                assert idx+1 == len(col)
                count['full'] += 1
                node[0] = p
            if price == (named(p),) and idx+1 == len(col):
                assert key < stack[p][2]
                count['simple'] += 1
                if length == stack[p][1]:
                    count['simple_equal'] += 1
            if h[1]:
                physical(h[1], j, count, stack)


def run_b(count=120, seed=719):
    rng = Random(seed)
    out = Counter()
    for j in range(7):
        root = bt_step(actual(5), j)
        assert gr.encode(root, check=False) == ((),) + A(j, 0) + pair_start(2*j)[:1]
        for _ in range(count):
            b = root
            for _step in range(52):
                if not b:
                    break
                physical(gr.encode(b, check=False), j, out)
                out['tables'] += 1
                b = bt_step(b, rng.choice((0, 0, 1, 1, 2, 2, 3)))
                n = len(tuple(_word(b)))
                if n > 1000:
                    break
                if n > 66 or n > 5 and rng.random() < 0.07:
                    b = _prefix(b, rng.randint(1, n-1))
    return dict(out)


def Q(p):
    return w.extend((), p, 0)


def H(p):
    return w.extend((), p, 1)


def insert(y, right, c, h, via=None):
    delta = len(y) - 1 - c
    new = cap(y, c, h, 1, via)
    def shift(x):
        return x if x < c else x+delta
    rs = tuple(shift(s) for s in right[:-1])
    assert rs[-1] < len(new)
    return new[:rs[-1]+1], rs, shift


def stations(y, right, pairs, pairs_low=()):
    tab = w.encode(y, check=False)
    assert right[-1] == len(tab)-1
    for p, g in pairs:
        assert p < g < right[0] and tab[g][p] >= H(p)
        for s in right:
            assert tab[s][p] >= Q(p) and tab[s][g] >= Q(p)
    for p, g in pairs_low:
        assert p < g < right[0] and tab[g][p] >= H(p)
        for s in right:
            assert tab[s][p] >= Q(p) and tab[s][g] >= zero
    return tab


def run_y(count=4):
    total = Counter()
    for n in range(10, 10+count):
        y0 = w.step((1,3,5), n)[:-1]
        for p in range(4, 2*n-10, 2):
            y = y0
            pairs = tuple((i, i+1) for i in range(2, p+3, 2))
            right = tuple(range(p+4, len(y), 2))
            for extra in range(2):
                if extra:
                    y, right, f = insert(y0, right, p, H(p), p+1)
                    pairs = tuple((f(i), f(j)) for i,j in pairs)
                z, g = pairs[-2]
                old = stations(y, right, pairs)
                a, rs, f = insert(y, right, g, Q(z))
                b, rt, h = insert(a, rs, z, H(z), f(g))
                new_pairs = tuple((h(f(i)), h(f(j))) for i,j in pairs)
                new = stations(b, rt, new_pairs, ((z, g),))
                tab = w.encode(a, check=False)
                assert new[h(z)][z] == Q(z)
                assert tab[f(g)][z] >= H(z)
                for c in range(len(y)-1):
                    for u in range(min(z,c+1)):
                        if u < c and old[c][u] < Q(u):
                            continue
                        active = old[-1][c] >= Q(u)
                        assert (tab[f(g)][c] >= Q(u)) == active
                        assert (new[h(z)][c] >= Q(u)) == active
                        assert all((new[s][c] >= Q(u)) == active for s in rt)
                        total['low_tests'] += 1
                for ctrl, donor in [(z,g),new_pairs[-2]]:
                    d, rw, r = insert(b, rt, ctrl, H(ctrl), donor)
                    pairs2 = tuple((r(i),r(k)) for i,k in new_pairs)
                    t = stations(d, rw, pairs2, ((r(z),r(g)),))
                    assert t[r(ctrl)][ctrl] == Q(ctrl)
                    total['extra_inserts'] += 1
                    total['max_width'] = max(total['max_width'],len(d))
                total['dual'] += 1
    return dict(total)


if __name__ == '__main__':
    import sys
    print(run_y())
    print(run_b(*map(int, sys.argv[1:])))
