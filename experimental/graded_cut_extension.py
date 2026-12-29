"""未补首截的扩充。用不要求换父上界的试片逐对检查，见 graded_cut_extension.md。"""

from collections import Counter
from functools import cmp_to_key
from itertools import product

from .graded_typed_cut import Cut, g


class Extended(Cut):
    ignore_late = False

    def tree(self, t, oldflags):
        if not t.tip.k % 2:
            return super().tree(t, oldflags)
        rank = t.tip.k // 2
        use = oldflags[: rank + 1]
        assert len(use) == rank + 1
        raw, hi = t.tip.core
        active = False
        out = ()
        W = (g.EMPTY, g.EMPTY)
        for p, h in raw:
            prev = W
            W = self.add(W, h)
            press = use[p] and self.le(self.low, W) and self.le(W, self.s)
            if press and self.ignore_late and self.le(self.low, prev):
                self.st["skipped"] += 1
                press = False
            if press and self.pure:
                late = self.le(self.low, prev)
                base = g.EMPTY if late else self.base
                self.st["late" if late else "pure"] += 1
                clipped = self.add(prev, base)
                assert self.le(self.low, clipped) and self.le(clipped, self.s)
                assert g.packets(self.bt, base, h) <= 0
                return g.Tree(g.Tip(t.tip.k, (out + ((p, base),), ()))), True
            d, v = g.split(h)
            part, hit = self.packet(v, use)
            if hit:
                self.st["inside price"] += 1
                return g.Tree(g.Tip(t.tip.k, (out + ((p, g.up(d, part)),), ()))), True
            out += ((p, h),)
            if press:
                return g.Tree(g.Tip(t.tip.k, (out, ()))), True
            if use[p] and not self.le(W, self.s):
                active = True
        hh, hit = self.group(hi, use + (active,))
        if hit:
            return g.Tree(g.Tip(t.tip.k, (raw, hh))), True
        tail, hit = self.packet(t.low, use)
        return g.Tree(t.tip, tail), hit


class Early(Extended):
    ignore_late = True


def point(j, r, kids=()):
    return g.Tree(g.Tip(2 * j + 1, (tuple(r), tuple(kids))))


def dual(j, pieces):
    a = g.Packet(tuple(pieces))
    return g.Tree(g.Tip(2 * j, (1, 2, 4, 7, g.yy.Weak(7, a))))


def witness():
    r = point(2, ((2, g.highest(1)), (1, g.EMPTY)))
    child = point(1, ((1, g.EMPTY),), (r,))
    z = point(0, ((0, g.up(2)),), (child,))
    test = (z,)
    gate = (g.up(1),)
    raw, hit = Cut(False, 0, gate, Counter())(test)
    tight, hit1 = Extended(False, 0, gate, Counter())(test)
    keep, hit2 = Early(False, 0, gate, Counter())(test)
    assert hit and hit1 and raw > () and test == tight
    assert not hit2 and test == keep
    assert g.packets(False, g.Packet(test), g.Packet(raw)) < 0


def audit(mode=Extended):
    witness()
    stats = Counter()
    q = 0
    low = g.EMPTY
    M = g.highest(1)
    one = g.Packet((), (1,))
    mid = g.Packet((point(0, ((0, g.EMPTY),)),))
    choices = (low, one, M, mid, g.highest(2), g.up(1), g.up(1, M), g.up(2))
    gates = (
        (g.up(1),),
        (g.up(2),),
        (g.up(1), g.up(1)),
        (g.up(2), g.up(1)),
        (g.up(2), low),
        (low, low, low),
    )
    for gate in gates:
        clip = mode(False, q, gate, stats)
        unchanged = Cut(False, q, gate, Counter())
        raw = set()
        for h, a, b in product(choices, repeat=3):
            for last in [((2, a), (1, b)), ((2, a), (0, b)), ((1, a), (0, b))]:
                r = point(2, last)
                for body in [
                    r,
                    point(2, ((2, g.Packet((r,))),)),
                    point(2, ((2, g.up(3)),), (dual(3, (r,)),)),
                ]:
                    child = point(1, ((1, h),), (body,))
                    for initial in [
                        ((0, g.up(3)),),
                        tuple((0, u) for u in gate + (low,)),
                    ]:
                        top = point(0, initial, (child,))
                        raw.add(g.Packet((top,)))
        order = cmp_to_key(lambda x, z: g.packets(False, x, z))
        previous = None
        for z in sorted(raw, key=order):
            a, hit = clip(z.kids)
            w = g.Packet(a)
            assert g.packets(False, w, z) <= 0, (gate, z, w)
            assert clip(a)[0] == a, (gate, z, w, clip(a))
            if previous is not None:
                assert g.packets(False, previous, w) <= 0, (gate, z, previous, w)
            previous = w
            original = unchanged(z.kids)[0]
            stats["changed"] += int(original != a)
            stats["old above"] += int(g.packets(False, z, g.Packet(original)) < 0)
            stats["checks"] += 1
            stats["hit"] += int(hit)
    print(mode.__name__, dict(stats), flush=True)


if __name__ == "__main__":
    audit()
    audit(Early)
