"""在公用次行树及双裸保留字中直接做未补首截，两侧都不用降帽。"""

from collections import Counter
from dataclasses import replace

from full import double_code as dc
from full import template_self as ts
from low.native_bt import _word, show_bt

from . import graded_letters as g
from . import graded_letters_caps as cap
from . import graded_preledger as pre
from . import graded_static as ph
from . import graded_support as support
from . import pulse_caps as pc
from .graded_surface_cut import children, fee


class Cut:
    def __init__(self, bt, n, s, st):
        self.bt = bt
        self.n = n
        self.s = s
        self.st = st
        self.ops = g.tw if bt else g.yy
        d, tail = g.split(s[-1])
        self.pure = d > 0 and tail == g.EMPTY
        self.low = s
        if self.pure:
            x = (
                g.Packet((g.Tree(g.Tip(2 * n, ((), g.sf.tg.HEAD))),))
                if bt
                else g.highest(n + 1)
            )
            self.base = g.up(d - 1, x)
            self.low = self.add(s[:-1], self.base)

    def le(self, a, b):
        return g.old._lex(a, b, lambda x, y: g.packets(self.bt, x, y)) <= 0

    def add(self, W, h):
        while W and g.packets(self.bt, W[-1], h) < 0:
            W = W[:-1]
        return W + (h,)

    def direct(self, tree):
        if not tree.tip.k % 2:
            return False
        W = (g.EMPTY, g.EMPTY)
        for p, w in tree.tip.core[0]:
            if p != self.n:
                break
            W = self.add(W, w)
            if W == self.s:
                return True
        return False

    def group(self, items, flags, top=False):
        output = []
        for t in items:
            if top and self.direct(t):
                self.st["stop"] += 1
                return tuple(output), True
            res, hit = self.tree(t, flags)
            output.append(res)
            if hit:
                return tuple(output), True
        return items, False

    def packet(self, v, flags):
        kids, hit = self.group(v.kids, flags)
        return (g.Packet(kids), True) if hit else (v, False)

    def core(self, core, flags):
        first = []
        for entry in core:
            if isinstance(entry, self.ops.Weak):
                part, hit = self.packet(entry.name, flags)
                if hit:
                    self.st["inside"] += 1
                    return tuple(first) + (replace(entry, name=part),), True
            elif self.bt:
                out = []
                for p, h in entry:
                    changed, hit = self.core(h, flags)
                    out.append((p, changed))
                    if hit:
                        return tuple(first) + (tuple(out),), True
            first.append(entry)
        return core, False

    def tree(self, t, oldflags):
        k = t.tip.k
        rank = k // 2
        use = oldflags[: rank + 1]
        assert len(use) == rank + 1
        if not k % 2:
            self.st["d"] += 1
            f, hit = self.core(t.tip.core, use[:-1])
            if hit:
                self.st["through_head"] += 1
                return g.Tree(g.Tip(k, f)), True
        else:
            raw, H = t.tip.core
            active = False
            out = ()
            W = (g.EMPTY, g.EMPTY)
            for p, h in raw:
                W = self.add(W, h)
                press = use[p] and self.le(self.low, W) and self.le(W, self.s)
                if press and self.pure:
                    self.st["pure"] += 1
                    return g.Tree(g.Tip(k, (out + ((p, self.base),), ()))), True
                d, v = g.split(h)
                part, hit = self.packet(v, use)
                if hit:
                    self.st["through_fee"] += 1
                    return g.Tree(g.Tip(k, (out + ((p, g.up(d, part)),), ()))), True
                out += ((p, h),)
                if press:
                    self.st["pay"] += 1
                    return g.Tree(g.Tip(k, (out, ()))), True
                if use[p] and not self.le(W, self.s):
                    active = True
            HH, hit = self.group(H, use + (active,))
            if hit:
                return g.Tree(g.Tip(k, (raw, HH))), True
        low, hit = self.packet(t.low, use)
        if hit:
            return g.Tree(t.tip, low), True
        return t, False

    def __call__(self, kids):
        return self.group(kids, (False,) * self.n + (True,), True)


def typed(V, u, s, stack, m, st):
    if not V:
        return
    path = stack[u]
    src = g.bpacket(V, u + 1, 0, len(V), u, path)
    assert not src.v
    w = tuple(g.bfee(pc.mount(a, u), u, path) for a in s)
    I, hit = Cut(True, len(path) - 1, w, st)(src.kids)
    raw = []
    g.put_bkids(raw, u + 1, u, path, g.Packet(I))
    assert tuple(raw) == cap.cutthrough(V, u, s), ("slot", s, V, I)
    front = g.get(True)

    def T(kids):
        return tuple(front.tree(t, m) for t in kids)

    V1 = T(src.kids)
    w1 = tuple(front.tree(g.Tree(g.Tip(1, ((), ())), h), m).low for h in w)
    state = Counter()
    J, hit1 = Cut(False, len(path) - 1, w1, state)(V1)
    assert hit == hit1 and T(I) == J, ("other", src.kids, I, V1, J)
    assert state["through_head"] == st["through_head"] - st["head_total"]
    st["head_total"] = st["through_head"]
    st["trials"] += 1
    st["hit"] += int(hit)


def inspect(t, st, m, stack=(), extra=False):
    base = len(stack)
    frames = ph.paths(t, stack) if stack else ph.paths(t[1:], ph.names.ROOT)
    for i, c in enumerate(t):
        x = i + base
        src = frames[: x + 1]
        if src[x]:
            j = i + 1
            while j < len(t) and t[j][0][0] == x:
                y = base + j
                r = t[j]
                s = pc._force(r, x, y)
                Z = ph.port(c, x, s)
                if (
                    Z is not None
                    and all(cap.earlier(v, x) for v in s)
                    and r == cap.target(s, x, Z, x, y)
                ):
                    j0 = pc._high(t, i + 1, x, s, base)
                    A = t[i + 1 : j0]
                    V = t[j + 1 : pc._high(t, j + 1, y, s, base)]
                    typed(children(A, c, src), x, fee(s, x, src), src, m, st)
                    dst = frames[: y + 1]
                    typed(children(V, r, dst), y, fee(s, y, dst), dst, m, st)
                j = ph._end(t, j + 1, y)
            if extra:
                for s in ph.local_list(t, i, x):
                    if s <= pc.BASE or not all(cap.earlier(h, x) for h in s):
                        continue
                    j = pc._high(t, i + 1, x, s, base)
                    if j > i + 1:
                        typed(
                            children(t[i + 1 : j], c, src),
                            x,
                            fee(s, x, src),
                            src,
                            m,
                            st,
                        )
        for _, h in c:
            if h:
                inspect(h, st, m, src, extra)


def audit(d=2, n=100, seed=611, mode=1, limit=88, after=350, extra=0):
    st = Counter()
    seen = set()
    if mode == 7:
        from .graded_low_heads import paths

        items = paths(d, n)
    else:
        items = pre.cases(d, n, seed, mode)
    for t in items:
        if t in seen or not all(t[1:]) or len(tuple(_word(t))) > limit:
            continue
        seen.add(t)
        h = g._encode(t)
        if dc.tree(True, h).head != h or not ts.stable(True, h):
            continue
        h = support.canonical(True, h)
        u = ph.upper(g._decode(h))
        if len(tuple(_word(u))) > after:
            continue
        try:
            inspect(u, st, len(ts.leaves(True, h)), extra=extra)
        except Exception:
            print("FAIL", show_bt(t), show_bt(u), flush=True)
            raise
        st["terms"] += 1
    return dict(st)


if __name__ == "__main__":
    import sys

    print(audit(*map(int, sys.argv[1:])))
