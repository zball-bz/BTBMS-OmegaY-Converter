"""核对从实位的折价向上追至 BT 低接前的保护入口。"""

from collections import Counter
from dataclasses import dataclass
from types import FunctionType

from full import double_code as dc
from full import template_self as ts
from full import weak_y as w
from low.native_bt import _copy, _word, show_bt

from . import graded_letters as g
from . import graded_letters_caps as c
from . import graded_letters_checks as source
from . import pulse_caps as pc
from .graded_scope import Scope


@dataclass(eq=False)
class Origin:
    addr: tuple
    level: tuple
    base: int
    i: int
    stack: tuple

    @property
    def pos(self):
        return self.base + self.i

    @property
    def row(self):
        return self.level[self.i]

    @property
    def mark(self):
        return self.stack[-1]


def prepare(b):
    b = c.outer(b, False)
    b = ((),) + c.top(b[1:], (c.ROOT,), False)
    return c.orders(b, False, branches=True)


def source_map(t, st):
    """模拟 low，保留每笔及其最低回复在进入 low 时的确切来源。"""
    root = Origin((-1,), t, 0, 0, (c.ROOT,))

    def down(T, stack, before, path):
        base = len(stack)
        out = []
        tags = []
        for i, col in enumerate(T):
            p = base + i
            raw = c.read(col, p, before)
            before += (raw,)
            orig = Origin(path + (i,), T, base, i, before)
            nxt = stack + (c.read(col, p, stack),)
            new, mark = [], []
            for k, (u, H) in enumerate(col):
                expr, areas = down(H, nxt, before, path + (i, k)) if H else ((), ())
                new.append((u, expr))
                mark.append(areas)
            new = tuple(new)
            stack += (c.read(new, p, stack),)
            out.append(new)
            tags.append((orig, tuple(mark)))
        z = tuple(out)
        for i in reversed(range(len(T))):
            q = base + i
            new = c.low_step(z, i, q, stack, False)
            if len(new) > len(z):
                assert len(new) == len(z) + 1
                origin, mark = tags[i]
                assert new[i + 1] == ((q, ()),) + _copy((z[i],), q, 1)[0]
                tags.insert(i + 1, (origin, ((),) + mark))
                st["wrap"] += 1
            elif len(new) < len(z):
                del tags[i + 1 : i + 1 + len(z) - len(new)]
                st["hidden"] += 1
            z = new
        return z, tuple(tags)

    V, fl = down(t[1:], (c.ROOT,), (c.ROOT,), ())
    # 转回全表索引，以便和空根的直接孩子共用一个地址。
    tags = {}

    def tagit(term, marks):
        assert len(term) == len(marks)
        out = []
        for row, (origin, fields) in zip(term, marks):
            assert len(row) == len(fields)
            new = tuple((p, tagit(h, m)) for (p, h), m in zip(row, fields))
            tags[id(new)] = origin
            out.append(new)
        return tuple(out)

    W = ((),) + tagit(V, fl)
    return root, W, tags


def annotated(bt, tags, m):
    """对压成 ε 的相同头沿第一次入口取原号，其余头按实子一一对齐。"""
    local = {}
    # 在私有命名空间执行读表，避免改写主模块，也不采用按价相等合并的缓存。
    env = dict(vars(g))
    env["up"] = g.up.__wrapped__
    for name in ("bchild", "bpacket", "bdual", "bfee"):
        func = getattr(g, name)
        env[name] = FunctionType(func.__code__, env, name, func.__defaults__)
    orig = env["bchild"]

    def wrap(t, base, i, end, S):
        v = orig(t, base, i, end, S)
        local[id(v.tip)] = tags[id(t[i])]
        return v

    env["bchild"] = wrap
    raw = env["bpacket"](bt, 0, 1, len(bt), 0, (0,)).kids
    cvt = g.get(True)
    final = {}

    def tree(t):
        return g.Tree(tip(t.tip), packet(t.low))

    def packet(p):
        return g.Packet(
            tuple(tree(u) for u in p.kids), ts.map_cnf(p.v, True, cvt.move_small)
        )

    def tip(t):
        if t == g.DELTA.kids[0].tip:
            return t
        if t.k % 2:
            r, high = t.core
            el = tuple((q, packet(p)) for q, p in r), tuple(map(tree, high))
            v = g.Tip(t.k, el)
        else:
            d, heads = g.old.pack(True, t, m)
            y = cvt.head(d)
            v = g.old.unroll(False, y, t.k, tuple(map(tip, heads)), m)
        final[id(v)] = local[id(t)]
        return v

    z = tuple(map(tree, raw))
    return z, final


def locate(q, v):
    offset = len(q.addr) - 1
    assert v.addr[:offset] == q.addr[:offset], (q.addr, v.addr)
    return (v.addr[offset] - q.addr[-1] - 1,) + v.addr[offset + 1 :]


def sweep(A, x, s, goal):
    """扫描到首次触界，另核对目标终末槽的付款父是否真正有效。"""
    b, h = c.split(s[-1])
    pure = bool(b and not h)
    low = pc.raise_grade(s[:-1], c.ref(x, b - 1)) if pure else s
    first = wanted = None

    def note(path, kind):
        nonlocal first, wanted
        if first is None:
            first = (path, kind)
        if path == goal and kind != "direct":
            wanted = kind

    def visit(T, base, valid, prefix):
        for i, row in enumerate(T):
            index = base + i
            if base == x + 1 and row[0][0] == x and s in set(pc.weights(row, index)):
                note(prefix + (i,), "direct")
            amount = ()
            reachable = False
            for j, (p, term) in enumerate(row):
                addr = prefix + (i, j)
                active = p >= x and valid[p - x]
                amount = pc.raise_grade(amount, pc.price(term, index))
                if pure and active and low <= amount <= s:
                    note(addr, "band")
                if term and term[0] != ((index, ()),):
                    visit(term, index + 1, valid + [False], addr)
                if not pure and active and amount == s:
                    note(addr, "hit")
                if active and amount > s:
                    reachable = True
            valid.append(reachable)

    visit(A, x + 1, [True], ())
    return first, wanted


def at_end(A, path):
    while path:
        r, k, *path = path
        if r + 1 != len(A) or k + 1 != len(A[r]):
            return False
        A = A[r][k][1]
    return True


def compulsory(T, stack, i):
    base = len(stack)
    record = c.flags(T, base, stack)
    for j in range(i + 1, len(T)):
        y = base + j - 1
        item = c.receipt(record[y])
        if item is None:
            return False
        payer, P, R = item
        if len(R) < 2:
            return False
        A = c.target(pc.raise_grade(P, R[0][1]), payer, R[1:], y, y + 1, True)
        if A != T[j]:
            return False
    return True


def with_receipts(A, path, stack):
    while path:
        r, k, *path = path
        if k + 1 != len(A[r]) or not compulsory(A, stack, r):
            return False
        stack = c.flags(A[: r + 1], len(stack), stack)
        A = A[r][k][1]
    return True


def before(t, root, st):
    """在还没识别低接和共享的位置，直接核实全部低位相对原发出的界。"""

    def down(T, older, path):
        base = len(older)
        stack = tuple(z.mark for z in older)
        for i, col in enumerate(T):
            row = c.read(col, base + i, stack)
            stack += (row,)
            v = Origin(path + (i,), T, base, i, stack)
            older += (v,)
            if row is not None:
                for l, a in row.slots:
                    if w.degree(l):
                        continue
                    x = w.root(l)
                    q = older[x]
                    f = v
                    while f.row[0][0] != x:
                        f = older[f.row[0][0]]
                        assert f.pos > x, ("earlier", x, l, v.addr)
                    assert f.mark
                    alpha = dict(f.mark.slots).get(l)
                    assert alpha and len(a) == 1 and a <= alpha, (
                        "grant",
                        x,
                        v.addr,
                        l,
                        a,
                        alpha,
                    )
                    if a < alpha:
                        assert row.slots[-1] == (l, a) and not c.receipt(row)
                        assert pc.price(col[-1][1], v.pos) == a[0]
                        certificate(q, v, st, allow_copies=True)
                        st["abated"] += 1
                    st["checked"] += 1
            for k, (_, H) in enumerate(col):
                if H:
                    down(H, older, path + (i, k))

    down(t[1:], (root,), ())


def certificate(q, v, st, strict=True, allow_copies=False):
    x = q.pos
    s = pc.grade(v.row, v.pos)
    b, tail = c.split(s[-1])
    if not c.earlier(s[-1], x):
        assert s[-1] == c.ref(x, b)
        s = pc.raise_grade(s[:-1], c.L(b + 1))
        st["pure"] += 1
    elif not tail:
        st["bare"] += 1
    else:
        st["positive"] += 1
    index = pc._high(q.level, q.i + 1, x, s, q.base)
    A = q.level[q.i + 1 : index]
    marker = q.mark
    h = s[-1]
    old = marker and any(
        h < r.gamma and s == pc.raise_grade(r.P, h) for r in marker.marks
    )
    new = marker and marker.open and s == pc.raise_grade(marker.grade, h)
    st["banked" if old else "open" if new else "no receipt"] += 1
    goal = locate(q, v) + (len(v.row) - 1,)
    path = c.cutthrough(A, x, s)
    end = c.through(A, x, s, q.stack)
    first, got = sweep(A, x, s, goal)
    check = {
        "exists": old or new,
        "inside": 0 <= goal[0] < len(A),
        "first": first is not None,
        "wanted": got,
        "fixed": end == A,
        "end": at_end(A, goal) if got else False,
    }
    if allow_copies and got and not check["end"]:
        check["end"] = with_receipts(A, goal, q.stack)
        st["not_last"] += 1
    if first:
        st["earlier" if first[0] != goal else "direct"] += 1
    st["deep" if len(goal) >= 4 else "shallow"] += 1
    if path != end:
        st["forced_copy"] += 1
    if len(goal) > 2:
        st["nest"] += len(goal) // 2 - 1
    if strict and not all(check.values()):
        raise AssertionError(
            (
                "invalid",
                check,
                q.addr,
                v.addr,
                goal,
                first,
                x,
                s,
                q.row,
                v.row,
                "A",
                A,
                "cut",
                path,
                "end",
                end,
                marker,
            )
        )
    for test, ok in check.items():
        if not ok:
            st["miss " + test] += 1


class Trace(Scope):
    def __init__(self, st, root, tags, strict):
        super().__init__(st)
        self.tags = tags
        self.memo = {}
        self.active = []
        self.root = root
        self.strict = strict

    def visit(self, tree, stack, direct):
        self.active.append(self.tags.get(id(tree.tip)))
        super().visit(tree, stack, direct)
        self.active.pop()

    def credit(self, row, path):
        super().credit(row, path)
        v = self.active[-1]
        self.memo[id(row)] = (row, v)
        if not self.pending or row.mode not in ("low", "old"):
            return
        l = row.slots[-1].h
        p = w.root(l)
        a = path[p].owner.supply.get(l, g.EMPTY)
        if row.slots[-1].a == a:
            return
        q = self.memo[id(path[p].row)][1] if p else self.root
        certificate(q, v, self.st, self.strict)


def check(b, st, size=300, strict=True):
    h = g._encode(b)
    if dc.tree(True, h).head != h or not ts.stable(True, h):
        return
    names = ts.leaves(True, h)
    if names:
        h = ts.rename(True, h, {v: ts.epsilon(True, j) for j, v in enumerate(names)})
    t = prepare(g._decode(h))
    if size and len(tuple(_word(t))) > size:
        return
    root, V, tags = source_map(t, st)
    pre = Counter()
    before(t, root, pre)
    st.update({"pre_" + k: v for k, v in pre.items()})
    assert V == ((),) + c.low(t[1:], (c.ROOT,), False)
    forest, index = annotated(V, tags, len(names))
    tracer = Trace(st, root, index, strict)
    tracer.apply(forest)


def scan(words, size=300, strict=1):
    st = Counter()
    used = set()
    for b in words:
        if b in used or () in b[1:]:
            continue
        used.add(b)
        try:
            check(b, st, size, strict)
        except Exception:
            print("FAIL", show_bt(b), flush=True)
            raise
    return dict(st)


def bic(d=1, n=2, k=2, size=300, strict=1):
    return scan(source.words(d, n, k), size, strict)


def rnd(d=2, n=200, seed=3421, size=300, strict=1):
    return scan(source.corpus(d, n, seed), size, strict)


def inner(d=2, n=500, seed=71, size=400, strict=1):
    from .graded_support import cases

    return scan(cases(d, n, seed), size, strict)


if __name__ == "__main__":
    import sys

    print({"b": bic, "r": rnd, "i": inner}[sys.argv[1]](*map(int, sys.argv[2:])))
