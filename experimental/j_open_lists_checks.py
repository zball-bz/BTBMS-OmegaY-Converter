"""同名多笔的有限核验。激活和末混合点平移条件见 j_open_lists.md。"""

from itertools import combinations_with_replacement
from math import inf

from full import weak_y as wy
from full.embedding import bt_standard
from full.ordinal_y import thin
from low.native_bt import bt_step

from . import j_open_lists as lists
from . import j_open_trees as trees
from . import j_open_trees_checks as oc
from .shift_y import concatenate, weak_entry

UNIT = ((),)
SMALL = ((), UNIT, UNIT * 2, ((), ((0, ()),)))


def examples(size=3, degree=2, bound=True, earlier=False, bodies=SMALL, slots=3):
    for head in oc.examples(size, degree, bound=bound):
        if len(head) < 2:
            continue
        x = len(head) - 1
        _, q, b = trees.key(x, head[-1][0][1])
        if not 0 <= q < inf or b:
            continue
        if not earlier and any(
            trees.key(i, c[0][1])[2] for i, c in enumerate(head[1:-1], 1)
        ):
            continue
        for n in range(2, slots + 1):
            for parts in combinations_with_replacement(bodies, n):
                term = lists._term(head, parts[::-1])
                if bt_standard(term):
                    yield term


def header_check(p, delta):
    m = len(p) - 2
    b = p[m]
    assert weak_entry(p, b)
    A = wy.encode(p + (b,), check=False)
    a = wy.bad_root(A[-1])
    ell = wy.extend((), 0, 0)
    assert 0 < a < m
    assert A[-1][:m] == A[m] and not any(A[-1][m:])
    assert A[m + 1][m] == ell and max(A[m + 1][a:]) == ell
    assert 0 < delta <= p[-1] - p[-2]
    return b


def branches(term, counts=range(4)):
    head, bodies = lists._read_slots(term)
    p, rest, delta = lists._opening(head, bodies)
    if not rest:
        return 0
    b = header_check(p, delta)
    words = tuple(thin(trees.invert(z)) for z in rest)
    w = concatenate(p, b, words)
    if not rest[-1]:
        more = concatenate(p, b, words + ((),))
        assert more[: len(w)] == w and more[-1] - more[-2] == p[-1] - b
        return 0
    count = 0
    for k in counts:
        last = bodies[-1]
        if not last[-1]:
            # 此处末列至少有两笔，故 BT 只重复 k 份。
            target = lists._term(head, bodies[:-1] + (last[:-1],) * k)
            assert bt_step(term, k) == target
            v = concatenate(p, b, words[:-1] + (words[-1][:-1],) * (k + 1))
        else:
            target = lists._term(head, bodies[:-1] + (bt_step(last, k),))
            assert bt_step(term, k) == target
            v = concatenate(p, b, words[:-1] + (wy.step(words[-1], k, check=False),))
        assert wy.step(w, k, check=False) == v
        count += 1
    return count


def audit(*args, check_branches=False, **kwargs):
    n = steps = 0
    previous = ()
    for t in sorted(examples(*args, **kwargs)):
        y = lists.invert(t)
        assert y > previous and lists.predict(y) == t
        previous = y
        if check_branches:
            steps += branches(t)
        n += 1
    return n, steps


if __name__ == "__main__":
    print(audit(check_branches=True))


def extension_audit(size=3):
    """§1。两种判断分别只查 U 及只查末列可接的裸父。"""
    count = possible = 0
    for seed in oc.examples(size):
        if len(seed) < 2:
            continue
        x = len(seed) - 1
        extensions = [seed]
        for p in range(x):
            fees = [(), trees.height(x, 1, -1), trees.height(x, 1, inf)]
            fees += [trees.height(x, 1, q) for q in range(p + 1)]
            for h in fees:
                k = (p, h)
                if k == seed[-1][0]:
                    continue
                t = seed[:-1] + (seed[-1] + (k,),)
                if bt_standard(t):
                    extensions.append(t)
        for t in extensions:
            p, h = t[-1][-1]
            more = h + (((x, ()),),)
            u = t[:-1] + (t[-1][:-1] + ((p, more),),)
            extra = any(bt_standard(t[:-1] + (t[-1] + ((q, ()),),)) for q in range(x))
            assert bt_standard(u) == extra
            count += 1
            possible += int(extra)
    return count, possible
