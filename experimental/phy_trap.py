"""含等号路径的唯一失败，与直接原生 Y 表在同一批输入上的反例。"""

from collections import Counter

from experimental import graded_letters as api
from experimental import graded_static as g
from experimental import pulse_caps as pc
from experimental.physical_image import inverse, supports
from experimental.physical_low_image import check_low, recover
from experimental.physical_reverse_checks import (
    Outside,
    b_test,
    cells,
    check_root,
    returns,
    scan,
)
from full.embedding import bt_standard
from low.native_bt import _copy

if __package__:
    from .outer_bt_examples import I, audit_table, bare
    from .phy_late import H, K, L, row
    from .phy_trap_y import boundary
else:
    from outer_bt_examples import I, audit_table, bare
    from phy_late import H, K, L, row
    from phy_trap_y import boundary


def anchors(k, d):
    return (((0, L(1, d + 2)),), ((1, L(2, d + 2)),)) + tuple(
        ((1 if i == 3 else i - 1, L(i, d + 1)), (0, L(i, d + 2)))
        for i in range(3, k + 3)
    )


def letter(k, d, z, i, p):
    a = row(k, d, z - 1, i, p - 1)
    return _copy((a,), 2, 1)[0]


def initial(k, d, bad=False, top=False, low=False):
    assert k >= 2 and d >= 0 and (not low or top)
    t = I + anchors(k, d)
    for i in range(k + 1 if top else 1):
        z = len(t)
        t += (letter(k, d, z, i, z - 1),)
        if low and i:
            t += (bare(z) + letter(k, d, z + 1, i, z - 1),)
    z = len(t)
    tail = L(z, d + 1) + ((bare(z),) if bad else ())
    return t + (((z - 1, tail),),)


def middle(k, d, bad=False, low=False):
    A = initial(k, d, bad, True, low)[1:]
    E = anchors(k, d)[:2] + (((1, K(3, 0, d)),),)
    D = anchors(k, d) + (((k + 2, H(k + 3, k + 2, d)),),)
    c = k + 8
    V = E + (((0, L(4, d + 1)),),) + _copy(A, 0, 4)
    U = (
        I
        + E
        + (((0, L(4, d + 1)),),)
        + _copy(D, 0, 4)
        + (bare(0, 0, 0),)
        + _copy(V, 0, c)
    )
    return I + V, U


def audit(t, top=False):
    errs = []
    stats = Counter()
    for z, stack in cells(t):
        b_test(z, stack, stats)
        check_root(z, stats, top)
        for x, Q, j, late, required in returns(z, stack):
            if not x.x and Q <= pc.BASE:
                continue
            if x.pure == Q or x.mark and x.mark[1] == Q:
                continue
            if not top and x.path[x.x] and not late and g.port(x.c, x.x, Q) is not None:
                continue
            if z.body and z.key() >= x.key():
                p = z.c[j][0]
                while p > x.x:
                    p = stack[p].send(Q)
                errs.append((x.x, z.x, j, late, required, p == x.x))
    return errs


def check(k, d):
    good, wrong = boundary(k, d)
    count = Counter()
    for bad, head in [(False, good), (True, wrong)]:
        b = initial(k, d, bad)
        w = initial(k, d, bad, True)
        once, u = middle(k, d, bad)
        t = middle(k, d, bad, True)[1]
        assert list(map(len, (b, w, once, u, t))) == [
            k + 5,
            2 * k + 5,
            2 * k + 9,
            3 * k + 17,
            4 * k + 17,
        ]
        assert supports(b) and bt_standard(b) == (not bad)
        if not bad:
            audit_table(b)
        assert g.wave(b, None, False) == w and g.wave(w, None, True) == b
        e = []
        assert (
            g.post(
                w,
                False,
                lambda old, i, q, s, new, *_, events=e: events.append((q, s, new)),
            )
            == u
        )
        assert e == [(0, (g.g.L(d + 1),), once), (0, ((),) * 3, u)]
        assert g.post(u, True) == w
        assert g.inflate(b) == t and g.deflate(t) == b
        check_low(t, Counter())
        assert recover(t) == u
        assert audit(w, True) == (
            [(3, 2 * k + 3, k - 1, True, True, False)] if bad else []
        )
        assert audit(u) == (
            [(k + 15, 3 * k + 15, k - 1, True, True, False)] if bad else []
        )
        if bad:
            try:
                inverse(u)
            except Outside as exc:
                assert exc.args[0] == ("body", "start", k + 15, 3 * k + 15, k - 1)
            else:
                raise AssertionError("漏查同额")
        else:
            scan(w, Counter(), "top")
            assert inverse(u) == b
        # 只取局部写出结果。坏例在真正入口或标准性核查中必须被拒绝。
        trial = api.Front(True).resolve(True, api._encode(b))
        assert trial == head
        article = api.bread(api._encode(t))
        moving = api.Front(True)
        shared = tuple(moving.tree(tree, 0) for tree in article)
        assert api.yread(head) == shared and api.ywrite(shared) == head
        if not bad:
            assert api.Front(True).head(api._encode(b)) == head
            assert api.Front(False).head(head) == api._encode(b)
        count["strict-only accepted"] += 1
        count["f only failed"] += int(bad)
        count["raw stages"] += 3
        count["Y/BT trial"] += 1
    return count


def run():
    out = Counter()
    for k, d in [(2, 0), (3, 1), (3, 0), (4, 2), (7, 1)]:
        out.update(check(k, d))
    return out


if __name__ == "__main__":
    print(run())
