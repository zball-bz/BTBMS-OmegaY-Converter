"""把相对实头的各早名片换成给不同真旧号的实收费，独立检查入口、各时刻及完整换侧。"""
from __future__ import annotations

from collections import Counter
from random import Random

from full import template_weak as tw, double_code as dc, template_self as ts
from full.embedding import bt_standard
from low.native_bt import show_bt, _word
from experimental import graded_letters as main, graded_static as g, graded_switch, graded_preledger
if __package__:
    from .physical_block import level
    from .physical_low_image import inverse
    from .physical_reverse_checks import scan
    from .physical_inverse_steps import visit
    from .physical_old_nominal import terms
else:
    from physical_block import level
    from physical_low_image import inverse
    from physical_reverse_checks import scan
    from physical_inverse_steps import visit
    from physical_old_nominal import terms


def graft(h, sub, j):
    """j 个公用正根，低片 W 各用一个旧号和一份首费为正的标准单根表。"""
    assert j > 0 and h[:2] == ((), dc.HEAD)
    assert all(0 <= r < j for r, _ in sub.values())
    assert sorted(sub.values()) == [sub[k] for k in sorted(sub)]
    assert len(set(sub.values())) == len(sub)
    n = max([level(tw.build(h), 0)] + [level(v, 0) for _, v in sub.values()]) + 1

    def shift(D, r, b):
        return tuple(tuple((p+b-1 if p else r, shift(J, r, b)) for p, J in C) for C in D)

    def insert(f, stack, b):
        out = []
        for c in f:
            if isinstance(c, tw.Weak):
                u = stack[c.parent]
                r, D = sub[c.name]
                for C in shift(D[1:], r, b+len(out)):
                    assert C[0][0] != r or C[0][1]
                    if C[0][0] == r:
                        C = ((u, ()),) + C
                    out.append(C)
            else:
                z = b + len(out)
                out.append(tuple((stack[p], insert(h1, stack+(z,), z+1)) for p, h1 in c))
                stack += (z,)
        return tuple(out)

    stem = ((),) + tuple(((i-1, (((i, ()), (i, ())),) * (j-i+n)),) for i in range(1, j+1))
    return stem + (((j, ()), (j, ())),) + insert(h[2:], (j, j+1), j+2) + (((0, ()),)*3,)


def classes(depth):
    for t in graded_switch.grow(((), dc.HEAD), depth):
        if not graded_switch.accepts(t):
            continue
        d = t[1:]
        if dc.tree(True, d).head != d:
            continue
        h = tw.code(t)
        if tuple(tw.names(h)):
            yield h


def materials(k, seed, mode):
    if mode == 0:
        values = graded_preledger.cases(2, k, seed, 0)
    elif mode == 1:
        values = (terms(d, l, n, j)[0] for d in (1, 2) for l in range(3)
                  for n in (1, 2) for j in (1, 2))
    else:
        raise ValueError(mode)
    return sorted({t for t in values if len(t) > 1
                   and all(C and (C[0][0] or C[0][1]) for C in t[1:])
                   and (len(tuple(_word(t))) < 40 or mode) and bt_standard(t)})


def inputs(k, d, seed, jmax, mode):
    rng = Random(seed)
    H = list(classes(d))
    V = materials(k, seed, mode)
    for _ in range(k):
        h = rng.choice(H)
        keys = sorted(set(tw.names(h)))
        j = rng.randint(1, jmax)
        vals = sorted((rng.randrange(j), w) for w in rng.sample(V, len(keys)))
        ms = dict(zip(keys, vals))
        yield h, ms, graft(h, ms, j)


def audit(k=60, d=5, seed=56, jmax=4, mode=0, move=200, turn=0):
    st = Counter()
    for h, ms, t in inputs(k, d, seed, jmax, mode):
        try:
            scan(t, Counter(), 'native', True)
            assert bt_standard(t) and ts.stable(True, main._encode(t))
            U = g.upper(t)
            m = len(tuple(_word(U)))
            assert g.upper(U, True) == t
            if m <= move:
                scan(U, Counter(), 'start')
                assert visit(U, st) == g.post(U, True)
                assert inverse(g.inflate(t)) == t
                st['details'] += 1
            if m <= turn:
                y = main.invert(t)
                assert main.predict(y) == t
                st['rounds'] += 1
                st['longest_y'] = max(st['longest_y'], len(y))
            st['inputs'] += 1
            st['W'] += len(tuple(tw.names(h)))
            st['max_atoms'] = max(st['max_atoms'], len(tuple(_word(t))))
            st['max_U'] = max(st['max_U'], m)
            st['names'] = max(st['names'], len(ms))
            st['mixed'] += len(set(r for r, _ in ms.values())) > 1
        except Exception:
            print('failed', show_bt(t), h, ms, flush=True)
            raise
    return dict(st)


if __name__ == '__main__':
    import sys
    print(audit(*map(int, sys.argv[1:])))
