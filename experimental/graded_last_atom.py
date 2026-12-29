"""在实头的第一个给定 ε 叶处停止。见 graded_last_atom.md。"""

from collections import Counter
from dataclasses import replace
from itertools import chain
from random import Random

from full import double_code as dc
from full import template_self as ts
from full import template_y_weak_epsilon as ep
from low.native_bt import _word

from . import graded_letters as g
from . import graded_letters_checks as source
from . import graded_support as support


def cnf(t, a):
    """返回 (首次 a 截点, 是否曾遇到 a)，未遇时原样返回。"""
    if isinstance(t, ep.Atom):
        return t, t.name == a
    r = []
    for v in t:
        x, yes = cnf(v, a)
        r.append(x)
        if yes:
            if len(r) == 1 and isinstance(x, ep.Atom):
                return x, True
            return tuple(r), True
    return t, False


def cut(bt, h, a):
    """a 为当前侧的一个实际 ε 名字，h 是一个双裸实头。"""
    side = ts.side(bt)
    ops = g.tw if bt else g.yy

    def walk(code):
        q = []
        for v in code:
            if isinstance(v, ops.Weak):
                t, yes = cnf(ep.cnf(v.name, side), a)
                if yes:
                    q.append(replace(v, name=ep.restore_cnf(t, side)))
                    return tuple(q), True
            elif bt:
                row = []
                for u, f in v:
                    k, yes = walk(f)
                    row.append((u, k))
                    if yes:
                        q.append(tuple(row))
                        return tuple(q), True
            q.append(v)
        return code, False

    code, hit = walk(ts.raw(bt, h))
    if not hit:
        raise ValueError("此实头未用该 ε 名")
    return ops.build(code)[1 if bt else 2 :]


def verify(bt, h, st=None):
    if st is None:
        st = Counter()
    trans = g.get(bt)
    ans = trans.head(h)
    assert g.get(not bt).head(ans) == h
    st["heads"] += 1
    seq, expected = [], []
    for a in ts.leaves(bt, h):
        b = trans.move_small(a)
        x = cut(bt, h, a)
        y = cut(not bt, ans, b)
        seq.append(x)
        expected.append(y)
        st["cuts"] += 1
        if x == h:
            st["first_at_end"] += 1
        assert x <= h and y <= ans and (x == h) == (y == ans)
        for side, value in ((bt, x), (not bt, y)):
            dc.least(side, value)
            assert dc.tree(side, value).head == value
        assert trans.head(x) == y
        assert g.get(not bt).head(y) == x
    assert sorted(range(len(seq)), key=seq.__getitem__) == sorted(
        range(len(expected)), key=expected.__getitem__
    )
    return st


def variants(bt, h, rng):
    """将每个不同弱名替换成含 1–3 枚给定 ε 名的正规式。"""
    ops = g.tw if bt else g.yy
    code = ts.raw(bt, h)
    names = sorted(set(ops.names(code)))
    if not names:
        return
    a, b, c = [ep.Atom(ts.epsilon(bt, j)) for j in range(3)]
    recipes = [
        lambda j: (b,) * j + (a,),
        lambda j: (c,) * (j + 1) + ((b, a),) + ((),),
        lambda j: (c,) * j + ((b, b), (b, a)),
        lambda j: (c,) * j + ((b, a, a), (a, a), a),
        lambda j: (b,) * (j + 1) + rng.choice([(), ((),), (a,), (a, ())]),
    ]
    seen = set()
    for recipe in recipes:

        def change(j, recipe=recipe):
            z = recipe(j)
            if len(z) == 1 and isinstance(z[0], ep.Atom):
                z = z[0]
            assert ep.valid_cnf(z)
            return ep.restore_cnf(z, ts.side(bt))

        table = {v: change(k) for k, v in enumerate(names)}
        f = ops.build(ops.relabel(code, table))[1 if bt else 2 :]
        if f not in seen:
            seen.add(f)
            yield f


def cases(d, n, seed):
    for b in chain(source.corpus(d, n, seed), support.cases(d, n, seed)):
        if () in b[1:] or len(tuple(_word(b))) > 52:
            continue
        h = g._encode(b)
        f = dc.tree(True, h).head
        yield True, f
    for h in source.candidates((4, d + 9), 2):
        if any(isinstance(a, g.yy.Weak) for a in ts.raw(False, h)):
            yield False, h


def audit(d=2, n=30, seed=128):
    st = Counter()
    rng = Random(seed)
    seen = set()
    for bt, h in cases(d, n, seed):
        if (bt, h) in seen:
            continue
        seen.add((bt, h))
        try:
            dc.least(bt, h)
            if dc.tree(bt, h).head != h:
                continue
        except ValueError:
            continue
        for f in variants(bt, h, rng):
            try:
                verify(bt, f, st)
            except Exception:
                print("FAIL", bt, h, f, flush=True)
                raise
    return dict(st)


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))
