"""参数化核验升层时两本字典中的同一数字，以及反读时的实际请求。"""

from collections import Counter
from itertools import chain

from experimental import graded_letters as g
from experimental.strong_crown import crown, open_crown
from full import double_code as dc
from full import strong as st
from full import template_self as s
from full import weak_y as wy
from full.embedding import bt_standard
from low.native_bt import show_bt

A = dc.HEAD
Y0 = (1, 2, 5, 7)
B0 = ((), ((0, (((1, ()),),)),), ((1, ()), (0, ())))
H = ((1, (((2, ()),),)),)


def bare(*fathers):
    return tuple((p, ()) for p in fathers)


def weak(bt, m, i, base=None):
    if bt:
        assert base is not None
        return (bare(m),) + (bare(base, base),) * (i + 1)
    return (m + 1,) + (m + 3,) * (i + 1)


def base_head(bt, i):
    if bt:
        return (A, bare(1, 1, 1)) + weak(True, 2, i, 3)
    return (4, 8) + weak(False, 8, i)


def upper(bt, ranks):
    if bt:
        h = (A, H)
        for i in ranks + (0,):
            h += weak(True, 2, i, len(h) + 1)
        return h
    return (4, 9) + tuple(chain.from_iterable(weak(False, 9, i) for i in ranks + (0,)))


def offset(v, k):
    return tuple(tuple((p + k if p else 0, offset(h, k)) for p, h in c) for c in v)


def layer(bt, heads, j):
    if bt:
        h = (A, H)
        for e in heads:
            h += (bare(2, 0),) + offset(e[1:], len(h))
        return h + weak(True, 2, j, len(h) + 1)
    return (4, 9) + tuple(n + 7 for e in heads for n in e) + weak(False, 9, j)


def absolute(bt, h):
    if bt:
        return B0 + offset(h, 2)
    return (1, 3, 4) + Y0[1:] + h


def ids(bt, h):
    return tuple(s.index(bt, v) for v in s.leaves(bt, h))


def check_step(bt, h, heads, j):
    atoms = tuple(sorted(set(heads)))
    ranks = tuple(1 + atoms.index(t) for t in heads)
    u = upper(bt, ranks)
    x = s.lift(bt, h)
    assert x.word == (u,)
    assert x.old == (s.epsilon(bt, j),)
    assert x.high == atoms
    assert s.unpack(bt, x) == h
    assert s.stable(bt, u) and not s.stable(bt, h)
    assert all(t < h for t in heads)
    assert ids(bt, u) == tuple(range(len(atoms) + 1))
    assert ids(bt, h) == tuple(sorted({j} | {n for e in heads for n in ids(bt, e)}))
    return u


def check_absolute(y, b):
    Y = absolute(False, y)
    B = absolute(True, b)
    assert wy.standard(Y) and bt_standard(B)
    assert st.least(y) == Y0
    assert dc.least(True, b) == B0
    assert dc.decode(False, (y,)) == Y0 + y
    assert dc.decode(True, (b,)) == B
    assert dc.encode(False, open_crown(Y)) == (y,)
    assert dc.encode(True, B) == (b,)
    assert crown(Y0 + y) == Y
    assert g.predict(Y) == B and g.invert(B) == Y


def row(indices, j):
    assert indices and tuple(sorted(indices, reverse=True)) == indices
    records = []
    for bt in (False, True):
        heads = tuple(base_head(bt, i) for i in indices)
        h = layer(bt, heads, j)
        u = check_step(bt, h, heads, j)
        assert all(s.stable(bt, x) for x in heads)
        records.append((h, u, heads))
    y, b = records
    for bt, (source, target) in enumerate(((y, b), (b, y))):
        q = g.Front(bool(bt))
        assert q.head(source[0]) == target[0]
        assert q.requests == sorted(set(source[2])) + [source[1]]
        assert q.head(source[1]) == target[1]
    check_absolute(y[0], b[0])
    return y, b


def tower(i, values):
    assert values
    table = []
    for bt in (False, True):
        h = base_head(bt, i)
        base = h
        for n, j in enumerate(values, 1):
            prev = h
            h = layer(bt, (prev,), j)
            u = check_step(bt, h, (prev,), j)
            expected = 5 + 3 * n if bt else 2 + 2 * n
            assert s.count(bt, h) == expected
        table.append((h, base, u))
    y, b = table
    for bt, (source, target) in enumerate(((y, b), (b, y))):
        q = g.Front(bool(bt))
        assert q.head(source[0]) == target[0]
        assert q.requests == [source[1], source[2]]
    check_absolute(y[0], b[0])
    return y, b


def run():
    counters = Counter()
    for m in (1, 2, 3, 6, 8):
        dense = tuple(range(m, 0, -1))
        sparse = tuple(i * 2 + 1 for i in dense)
        x = row(dense, 0)
        y = row(sparse, 2)
        assert x[0][1] == y[0][1] and x[1][1] == y[1][1]
        assert x[0][0] < y[0][0] and x[1][0] < y[1][0]
        counters["dense and sparse pairs"] += 1
        counters["coincident labels"] += m
    for I, j in [((7, 7, 3, 2, 2, 0), 3), ((1, 1, 1), 1), ((1,), 22)]:
        row(I, j)
        counters["repeated or hidden"] += 1
    for i, js in [
        (1, (0,) * 4),
        (3, (1, 4, 1, 2)),
        (1, (0,) * 9),
        (9, (8, 3, 1, 2, 0, 4)),
    ]:
        tower(i, js)
        counters["towers"] += 1
        counters["nested unpacks"] += len(js)
    h = layer(True, (base_head(True, 1),), 0)
    print("I=(1),j=0", show_bt(absolute(True, h)))
    return counters


if __name__ == "__main__":
    print(run())
