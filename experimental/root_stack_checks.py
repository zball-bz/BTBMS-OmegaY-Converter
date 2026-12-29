"""核对任意次数同根栈、实际展开和多档递归插入。"""

from itertools import combinations_with_replacement, product

from full import double_code as dc
from full import strong
from full import weak_y as wy
from full.embedding import LIMIT, bt_standard
from full.normal_y import normalize
from low.native_bt import bt_step

from . import diagonal_lift as dl
from . import high_roots as high
from . import root_stack as root
from .strong_crown import crown, open_crown


def stacks(maximum=2, width=2, layers=3):
    rows = [
        tuple(reversed(t))
        for n in range(1, width + 1)
        for t in combinations_with_replacement(range(maximum + 1), n)
        if t.count(0) <= 1
    ]

    def walk(before):
        for row in rows:
            if before and row > before[-1]:
                continue
            current = before + (row,)
            if root._valid(current):
                yield root.Stack(current)
            if len(current) < layers and row[-1]:
                yield from walk(current)

    yield from walk(())


def audit(maximum=2, width=2, layers=3):
    prior = ()
    n = 0
    for b, k in sorted((k.bt(), k) for k in stacks(maximum, width, layers)):
        assert bt_standard(b)
        raw, y = k.raw(), k.y()
        assert strong.standard(raw) and wy.standard(y)
        assert normalize(raw) == crown(raw) == y and open_crown(y) == raw
        assert root.from_bt(b) == root.from_y(y) == root.from_y(raw, relative=True) == k
        assert prior < y
        prior = y
        n += 1
    return n


def branches(maximum=2, width=2, layers=3, *, steps=(1, 2), size=90, limit=None):
    count = raised = 0
    for i, (b, t) in enumerate(
        sorted((t.bt(), t) for t in stacks(maximum, width, layers))
    ):
        if limit is not None and i >= limit:
            break
        z = t.raw()
        if len(z) > size:
            continue
        if t.rows[-1][-1]:
            for n in steps:
                q = t.expand(n)
                assert q.bt() == bt_step(b, n)
                lo, y, hi = t.bracket(n)
                m = n - int(t.rows[-1] == (1,))
                assert lo < y < hi == wy.step(z, m, check=False)
                if m:
                    assert lo == wy.step(z, m - 1, check=False)
                count += 1
        if t.rows == ((0,),):
            continue
        for levels in ((maximum,), (maximum + 1, maximum)):
            new = t.lifted(levels)
            if len(new.raw()) > size:
                continue
            for bt, src, target in ((True, b, new.bt()), (False, z, new.raw())):
                a = dc.encode(bt, src)
                assert len(a) == 1
                bb = dl.raise_block(bt, levels, a[0], check=False)
                assert dc.encode(bt, target) == (bb,)
            if t.rows[-1][-1]:
                for n in steps:
                    k = t.expand(n).lifted(levels)
                    if t.rows[-1] == (1,):
                        assert new.expand(n - 1).bt() < k.bt() < new.expand(n).bt()
                    else:
                        assert new.expand(n) == k
            raised += 1
    return count, raised


def paths(d=4):
    count = 0
    seen = set()
    for m in range(1, d + 1):
        for width in range(m + 1):
            for p in product(range(3), repeat=width):
                t = bt_step(LIMIT, m - 1)
                for v in p:
                    t = bt_step(t, v)
                q = high.start(m - 1, p)
                assert q.bt() == t and root.as_stack(q).raw() == q.raw()
                assert q.y() == root.as_stack(q).y()
                assert high.from_bt(t) == q and high.from_y(q.y()) == q
                count += 1
                seen.add(t)
    return count, len(seen)


def huge(d=10**80):
    keys = [
        ((d,),),
        ((d, d, d),),
        ((d, d - 1), (d, d - 1), (d, d - 2)),
        ((d, d - 1), (d - 1, d - 1), (d - 1, 0)),
        ((d, d), (d, 0)),
        ((d, d), (d, d), (d, d), (d, 0)),
        ((d, 1), (0,)),
    ]
    ans = []
    for z in keys:
        k = root.Stack(z)
        y = k.y()
        assert wy.standard(y) and root.from_y(y) == k
        ans.append((len(y), len(str(max(y)))))
    return tuple(ans)


if __name__ == "__main__":
    print(audit())
    print(branches())
    print(paths())
    print(huge())
