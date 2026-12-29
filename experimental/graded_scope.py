"""在抽象次行树上逐次核实活动低价、终末降费、借用点及其真实作用域。"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from itertools import pairwise

from full import template_y_weak as yy
from full import weak_y as w

from .graded_ledger import (
    EMPTY,
    ROOT,
    actual_routes,
    add,
    bill,
    charge_routes,
    check_fee,
    cmp,
    contract,
    ensure,
    g,
    rowcmp,
    station,
)


@dataclass(eq=False)
class Owner:
    supply: dict
    single: tuple = ()


@dataclass(frozen=True)
class Cell:
    row: object
    owner: object = None


@dataclass(frozen=True)
class Claim:
    path: tuple
    l: tuple
    a: object


def rates(x, stack):
    q = len(stack) - 1
    out = {}
    for v in x.slots:
        if v.p == q and w.degree(v.h):
            loc = g.low_event(v.h, q)
            out[loc] = g.up(w.degree(v.h) - 1, g.highest(q + 1))
    if x.mode in ("lower", "turn", "share", "private"):
        l, D, _, u = x.final
        ensure(u == q, "seat")
        for v in stack[-1].slots:
            if w.degree(v.h) and v.h < l:
                loc = g.low_event(v.h, q)
                out[loc] = g.up(w.degree(v.h) - 1, g.highest(q + 1))
        out[l] = x.payload[0] if x.payload else g.up(D - 1, g.highest(q + 1))
    return out


def at_first(g0, row, n):
    if row.mode != "high" or row.debt[0][1] == EMPTY:
        return
    h = row.debt[0][1]
    _, tail = g.split(h)
    pure = tail == EMPTY
    o = row.offers[-1]
    stem = bill(n, add(o.P, o.upper))
    hi = g0.tip.core[1]
    t = hi[0] if hi else None
    if t and t.tip.k == g.sat(n):
        r, H = t.tip.core
        if pure:
            if rowcmp(r, stem) > 0 or r == stem and (H or t.low != EMPTY):
                return
        elif r[: len(stem)] == stem and (len(r) > len(stem) or t.low != EMPTY):
            return
    ensure(len(row.debt) == 1, "not a single latent")
    return o.upper


def siblings(children):
    ensure(
        all(g.old.trees(False, u, v) >= 0 for u, v in pairwise(children)),
        "sibling order",
    )


class Scope:
    def __init__(self, st=None):
        self.st = st if st is not None else Counter()
        self.live = set()
        self.pending = None

    def advance(self, path, starts=None):
        while self.pending:
            c = self.pending
            self.pending = None
            prev = c.path[-1].owner
            p = len(c.path) - 1
            top = prev.supply.get(c.l, EMPTY)
            ensure(cmp(c.a, top) <= 0, "over base", c.a, top)
            if prev in self.live:
                ensure(c.a == top, "early release", p, c.l, c.a, top)
                self.st["inside"] += 1
                continue
            new = None
            if starts == p and len(path) > p and path[p].row is c.path[p].row:
                new = path[p].owner
            after = new.supply.get(c.l, EMPTY) if new else EMPTY
            ensure(cmp(after, c.a) <= 0, "later higher", p, c.l, c.a, after)
            self.st["exit"] += 1
            if c.a == EMPTY:
                continue
            if new and after == c.a and c.l != new.single:
                self.st["reuse"] += 1
                continue
            self.st["extra"] += 1
            self.private(c.a, c.path, c.l)

    def private(self, f, path, l):
        _, tail = g.split(f)
        ensure(tail != EMPTY, "pure private")
        q = len(path) - 1
        check_fee(l, f)
        own = Owner({l: f}, l)
        use = path[:q] + (Cell(path[q].row, own),)
        self.advance(use, q)
        # 到本次末款才实际补出的私树，可能在最外层 advance 中才被读。
        # 它的第一副列到最后副列之间，沿当前次行链的严格早父仍在树内。
        # 不能把已从递归栈退出的那些发出者误判成也已离开真实底树。
        temporary = {v.owner for v in path[:q] if v.owner is not None} - self.live
        temporary.add(own)
        self.live.update(temporary)
        try:
            self.body(f, use)
        finally:
            self.live.difference_update(temporary)

    def body(self, f, path):
        _, tail = g.split(f)
        pieces = tuple(g.old.contract(tail))
        ensure(g.old.bill(pieces) == tail, "private fee")
        for v in pieces:
            self.advance(path)
            self.visit_packet(v, path)

    def visit_packet(self, p, path, direct=False):
        siblings(p.kids)
        for t in p.kids:
            self.visit(t, path, direct)
        if p.v:
            self.advance(path)

    def credit(self, row, path):
        for j, v in enumerate(row.slots):
            if w.degree(v.h):
                continue
            if row.mode in ("turn", "lower") and v.h > row.final[0]:
                continue
            p = w.root(v.h)
            actor = path[p].owner
            ensure(actor is not None, "missing owner", p, row.mode, v.h)
            charge = actor.supply.get(v.h, EMPTY)
            last = j + 1 == len(row.slots) and row.mode in ("low", "old")
            if not last:
                ensure(v.a == charge, "interior fee", row.mode, v.h, v.a, charge)
                self.st["normal"] += 1
            else:
                ensure(
                    cmp(v.a, charge) <= 0, "terminal fee", row.mode, v.h, v.a, charge
                )
                if charge != EMPTY:
                    self.pending = Claim(path[: p + 1], v.h, v.a)
                    self.st["assigned"] += 1
                if charge != v.a:
                    self.st["discount"] += 1

    def visit(self, g0, stack, direct):
        j = g0.tip.k // 2
        use = stack[: j + 1]
        n = len(use)
        ensure(n == j + 1, "depth")
        starts = direct and n == len(stack)
        ensure(not g0.low.kids or g0.low.kids[0].tip.k <= g0.tip.k, "rank")
        if not starts and g0.low.kids:
            ensure(g.old.tips(False, g0.low.kids[0].tip, g0.tip) <= 0, "nonprimary low")

        if g0.tip.k % 2 == 0:
            if starts:
                use = use[:j] + (Cell(use[j].row, Owner({})),)
            self.advance(use, j if starts else None)
            for item in g0.tip.core[3:]:
                if isinstance(item, yy.Weak):
                    # 不能向 X_j 付次行，但从一裸转到 X_{j−1}
                    # 时的最后发送者恰是 X_j，首列仍受其约束。
                    ensure(
                        not item.name.kids or item.name.kids[0].tip.k < 2 * j,
                        "passive scope",
                    )
                    self.visit_packet(item.name, use)
                else:
                    self.advance(use)
            self.visit_packet(g0.low, use)
            return
        raw, hi = g0.tip.core
        siblings(hi)
        ensure(not hi or hi[-1].tip.k > g0.tip.k, "header")
        if g0.low.kids and g0.low.kids[0].tip.k == g0.tip.k:
            ensure(rowcmp(g0.low.kids[0].tip.core[0], raw) <= 0, "low row")
        if n < len(stack):
            ensure(rowcmp(raw, stack[n].row.raw) <= 0, "hidden backbone")

        rows = tuple(c.row for c in use)
        row = station(rows, raw, starts, self.st)
        charge_routes(rows, row, self.st)
        actual_routes(rows, row, self.st)
        contract(rows, g0, row, self.st)
        if starts:
            full = row.mode not in ("private", "share") or g0.low != EMPTY
            owner = Owner(rates(row, rows), () if full else row.final[0])
            use = use[:j] + (Cell(use[j].row, owner),)
        self.advance(use, j if starts else None)
        if starts:
            self.live.add(owner)
        self.credit(row, use)
        if row.mode in ("private", "share"):
            self.body(row.payload[0], use)
        else:
            leaf = at_first(g0, row, n)
            if leaf is not None:
                self.st["implicit"] += 1
                l = w.extend(row.offers[-1].H, n, 0)
                self.private(leaf, use + (Cell(row),), l)
        for t in hi:
            self.visit(t, use + (Cell(row),), True)
        self.visit_packet(g0.low, use)
        if starts:
            self.live.remove(owner)
        self.st[row.mode] += 1

    def apply(self, forest):
        siblings(forest)
        ensure(all(t.tip.k == 1 for t in forest), "root")
        top = (Cell(ROOT),)
        for t in forest:
            self.visit(t, top, True)
        self.advance(())
        self.st["cases"] += 1
        return self.st
