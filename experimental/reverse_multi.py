"""(1,4) 以下多枚一次高标的 BT → 原始 ω-Y 逆编译候选。

本程序不查询正向价格，也不调用 Y 标准化器。把 compile_bt 的结果交给
full.normal_y.normalize 得到标准词。区间和证明状态见 reverse_multi.md。
"""

from __future__ import annotations

from dataclasses import dataclass

from full import weak_y as wy
from low import native_bt as bt
from low import static_norm as st

from .reverse_open import (
    _K,
    DELTA,
    ONE,
    TWO,
    Unsupported,
    _depth,
    _encode,
    _first_above,
    _map,
    _names,
    _need,
    _permit,
    _requirements,
    _split,
    _unquote,
)

B_TOP = bt.parse_bt("(0)(1^(2,2)(2))")
Y_TOP = (1, 4)


@dataclass
class Stage:
    """一段普通行与紧随其后的高标。局部费用去掉前面各枚 Δ。"""

    parents: tuple
    owner: int
    extra: tuple
    levels: tuple
    roots: tuple

    @property
    def full(self):
        return bool(self.extra) and self.extra[0][0] == self.owner

    @property
    def price(self):
        return self.levels[-1][-1] if self.parents else ()

    @property
    def plain_delta(self):
        return self.extra == ((self.owner, DELTA),)


@dataclass
class Cell:
    """整列及反查的各段。第一父始终取整列底父。"""

    stages: tuple
    private_root: bool = False
    ghost: Cell | None = None

    def __post_init__(self):
        self.level = len(self.stages) - 1
        last = self.stages[-1]
        self.owner = last.owner
        self.extra = last.extra
        self.levels = last.levels
        self.roots = last.roots
        self.parents = (
            tuple(p for a in self.stages[:-1] for p in a.parents + (a.owner,))
            + last.parents
        )
        self.main = (
            self.owner >= 0 and bool(self.parents) and self.parents[0] == self.owner
        )
        self.price = last.price if self.main else ()
        self.full = last.full

    def stage(self, d):
        if d < len(self.stages):
            return self.stages[d]
        _need(
            d == len(self.stages) and self.owner >= 0 and self.stages[-1].plain_delta,
            "该父列没有可供本行的高标段",
        )
        return Stage((), -1, (), ((),), ())


def _lower(c, before):
    # 穿过一枚真实 Δ 后，段内普通行号重新从零起算。
    total = st.top(c)
    stages = []
    base = ()
    while True:
        d = len(stages)
        parents = []
        levels = [()]
        roots = []
        extra = []
        internal = False
        while base + levels[-1] < total:
            u = levels[-1]
            r = len(parents)
            j = max(p for p, w in enumerate(c) if w > base + u)
            w = c[j][d:]
            C = before[j].stage(d)
            if r < len(C.parents):
                _need(C.levels[r] == u, "普通行起点与先前的段不同")
                z = C.levels[r + 1]
                name = C.roots[r]
                if z > w and base + w == total and w == u + ONE:
                    z = w
                _need(z <= w, "缺少被越过的段内分点")
            elif r == len(C.parents):
                _need(C.levels[-1] == u, "普通末行起点与父列不符")
                name = j
                if C.owner < 0:
                    z = min(w, (_K(j),))
                else:
                    _need(C.full, "未饱和分支不可再开新行")
                    z = u + ONE
                    h = C.extra[0][1]
                    if h and w > z:
                        z = min(w, st.rise(u, _K(j) if h == DELTA else h))
                    _need(z == w or z == (_K(j),), "复合低行越过上限")
                _need(z > u and st.rise(u, z[-1]) == z, "一行无法补齐本段费用")
            else:
                while base + u < total:
                    j = max(p for p, w in enumerate(c) if w > base + u)
                    w = c[j][d:]
                    if w[0] == DELTA and base + (DELTA,) < total:
                        extra.append((j, DELTA))
                        internal = True
                        break
                    m = 0
                    while m < len(u) and u[m] == w[m]:
                        m += 1
                    extra.extend((j, h) for h in w[m:])
                    u = w
                break
            parents.append(j)
            levels.append(z)
            roots.append(name)
        owner = -1
        first = stages[0].parents[0] if stages else (parents[0] if parents else -1)
        if (
            parents
            and parents[0] == parents[-1] == first
            and levels[-1][-1]
            and len(parents) == len(before[first].stage(d).parents) + 1
        ):
            owner = first
        elif extra:
            owner = extra[0][0]
        C = Stage(tuple(parents), owner, tuple(extra), tuple(levels), tuple(roots))
        stages.append(C)
        if not internal:
            break
        base += (DELTA,)
    return Cell(tuple(stages))


def _plain_cut(A, i, base, old, ceiling):
    if old < TWO and not base:
        return old + ONE
    best = ceiling
    for x in range(i + 1, len(A)):
        if A[x][i] <= ONE:
            continue
        cap = A[st.child(A, x, i)][i]
        if A[x][i] > old:
            for p in range(i, x):
                w = A[x][p]
                if not old < w < best or w > A[x][i]:
                    continue
                if p != i and A[p][i] < w:
                    continue
                if _permit(A, i, w):
                    t = _first_above(w, old)
                    if t < cap:
                        best = t
        for _, e in st.parents((A[x],))[0]:
            if not e or len(e[0]) == 1 or e == _K(e[0][1][0][1]):
                continue
            for p, w in _requirements(e, x):
                if p < i or not old < w < ceiling:
                    continue
                if p > i and A[p][i] < w:
                    continue
                if _permit(A, i, w):
                    t = _first_above(w, old)
                    if t < cap and t < best:
                        best = t
    return best


def _high_cut(A, i, base, C):
    old = base + C.levels[-1]
    s = st.rise(old, _K(i) if C.extra[0][1] == DELTA else C.extra[0][1])
    for x in range(i + 1, len(A)):
        if A[x][i] <= old:
            continue
        cap = A[st.child(A, x, i)][i]
        for p in range(i, x):
            w = A[x][p]
            if not old < w < s or w > A[x][i] or (p != i and A[p][i] < w):
                continue
            t = _first_above(w, old)
            if t < cap:
                s = t
        for _, e in st.parents((A[x],))[0]:
            if not e or len(e[0]) == 1 or e == _K(e[0][1][0][1]):
                continue
            for p, w in _requirements(e, x):
                if p < i or not old < w < s or p > i and A[p][i] < w:
                    continue
                if _permit(A, i, w):
                    t = _first_above(w, old)
                    if t < cap:
                        s = t
    return s


def _splitpoint(A, i, C):
    for d, X in enumerate(C.stages):
        base = (DELTA,) * d
        ceiling = base + (_K(i),)
        if X.owner < 0:
            s = _plain_cut(A, i, base, base + X.levels[-1], ceiling)
            return s if s < ceiling else base + (DELTA,)
        if not X.full:
            return ONE
        if not X.extra[0][1]:
            return base + X.levels[-1] + ONE
        s = _high_cut(A, i, base, X)
        if s < ceiling:
            return s
    base = (DELTA,) * len(C.stages)
    ceiling = base + (_K(i),)
    s = _plain_cut(A, i, base, base, ceiling)
    return s if s < ceiling else base + (DELTA,)


class Frame:
    def __init__(self, g, *, outer=None, host=-1):
        self.first = host + 1
        self.host = host
        self.depth = _depth(g)
        self.cells = [] if outer is None else outer.cells[: self.first]
        prefix = () if outer is None else st.parents(outer.A[: self.first])
        self.A = st.rows(prefix + _encode(g, self.first))
        i = self.first
        while i < len(self.A):
            c = self.A[i]
            if outer is not None and c[host] and not any(c[self.first :]):
                main = self.cells[host]
                root = Cell(
                    (
                        Stage(
                            (host,),
                            main.owner,
                            (),
                            ((), ONE),
                            (main.stages[0].roots[0],),
                        ),
                    ),
                    True,
                )
                self.cells.append(root)
                self.A, split = _split(self.A, i, ONE)
                if not split and st.top(c) > ONE:
                    root.ghost = _lower(c + (ONE,), self.cells)
            else:
                C = _lower(c, self.cells)
                self.cells.append(C)
                s = _splitpoint(self.A, i, C)
                self.A, _ = _split(self.A, i, s)
            i += 1

    def emit(self, out, placed=None, following=(-1, False)):
        pos = {} if placed is None else dict(placed)
        A, rows = self.A, self.cells

        def put(stages):
            x = len(out)
            out.append(tuple(stages))
            return x

        def single(parents):
            return put(((tuple(parents), -1),))

        def auxiliary(x, payer=None):
            stages = list(out[x])
            a, q = stages[0]
            stages[0] = ((x,) + a[1:], q)
            if payer is not None:
                stages[-1] = (stages[-1][0], payer)
            return put(stages)

        def direct(x, d, payer=None):
            # 每段先走尽父列已有普通行，再进该段的一条新行。
            stages = []
            for k in range(d + 1):
                width = len(out[x][k][0]) if len(out[x]) > k else 0
                stages.append(((x,) * (width + 1), x))
            if payer is not None:
                stages[-1] = (stages[-1][0], payer)
            return put(stages)

        def next_of(i, d):
            if i + 1 == len(A):
                return following
            C = rows[i + 1]
            return (
                (
                    pos[C.parents[0]],
                    d <= C.level
                    and C.stages[d].owner == C.parents[0]
                    and C.stages[d].full,
                )
                if C.parents
                else (-1, False)
            )

        def attach(h, i, x, nxt, home=None):
            if h == DELTA:
                root = auxiliary(x)
                single((root, out[x][-1][1] if home is None else home))
            elif len(h[0]) > 1 and h == _K(h[0][1][0][1]):
                root = auxiliary(x)
                single((root, pos[h[0][1][0][1]]))
            elif next(_names(h), None) is not None:
                _need(_depth(h) < self.depth, "附高没有下降到真子层")
                child = Frame(_unquote(h, i), outer=self, host=i)
                pre = {k: v for k, v in pos.items() if k < i}
                pre[i] = x
                child.emit(out, pre, nxt)
            else:
                H = _unquote(h, 0)
                child = tuple(
                    () if c == ((0, ()),) else _map((c,), lambda p: p - 1)[0] for c in H
                )
                if not any(child):
                    for _ in range(len(child) - 1):
                        auxiliary(x)
                else:
                    _need(_depth(child) < self.depth, "附高没有下降到真子层")
                    inner = []
                    Frame(child).emit(inner)
                    offset = len(out)
                    for stages in inner:
                        if not stages[0][0]:
                            auxiliary(x)
                        else:
                            put(
                                [
                                    (
                                        tuple(offset + p for p in a),
                                        offset + q if q >= 0 else -1,
                                    )
                                    for a, q in stages
                                ]
                            )

        def reusable(i):
            C = rows[i]
            protection = (
                C.main
                and C.price == _K(C.owner)
                and rows[C.owner].stage(C.level).owner >= 0
                and bool(C.extra)
            )
            return protection or (i + 1 < len(A) and bool(A[i + 1][i]))

        def supply(i, x, C, nxt, ghost):
            d = C.level
            home = x
            tail = C.extra
            p, h = tail[0]
            q = C.owner
            if (
                not ghost
                and i + 1 < len(A)
                and h == DELTA
                and len(tail) == 1
                and A[i + 1][i] > (DELTA,) * (d + 1)
            ):
                return
            if not ghost and i + 1 < len(A) and reusable(i + 1):
                D = rows[i + 1]
                if D.level == d:
                    if p < q:
                        if (
                            D.owner == p
                            and D.parents == (i,) + C.parents[1:]
                            and D.extra == tail
                        ):
                            return
                    elif (
                        all(a == i for a in D.parents)
                        and len(D.stages[-1].parents) == len(C.stages[-1].parents) + 1
                    ):
                        if h == DELTA and D.owner == i and D.price == _K(i):
                            return
                        if h and D.owner == i and D.price == h and D.extra == tail[1:]:
                            return
                        if (
                            not h
                            and len(tail) > 1
                            and D.owner == tail[1][0]
                            and D.extra == tail[1:]
                        ):
                            return
            if (
                C.main
                and C.full
                and tail == ((q, ()),)
                and (ghost or i + 1 == len(A) or A[i + 1][i] <= ONE)
            ):
                attach(DELTA, i, x, nxt)
                auxiliary(x)
                return
            while tail:
                p, h = tail[0]
                if pos[p] < out[x][-1][1]:
                    if home == x:
                        home = len(out)
                    x = auxiliary(x, pos[p])
                    continue
                _need(pos[p] == out[x][-1][1], "剩余费用无法交回指定父号")
                tail = tail[1:]
                if h:
                    x = direct(x, d)
                    attach(h, i, x, (x, False) if tail else nxt, home)
                elif tail:
                    x = direct(x, d, pos[tail[0][0]])

        def finish(i, x, C, ghost=False):
            nxt = next_of(i, C.level)
            if C.main and not C.full:
                attach(C.price, i, x, (x, False) if C.extra else nxt)
            if C.owner >= 0:
                if C.extra:
                    supply(i, x, C, nxt, ghost)
                return
            D = C.stages[-1]
            if not D.parents or not D.price:
                return
            q = C.roots[-1]
            source = st.child(A, i, q)
            _need(rows[source].stage(C.level).owner == q, "缺少同层的主价供给点")
            g = pos[source]
            while out[g][0][0] and out[g][0][0][0] > pos[q]:
                g = out[g][0][0][0]
            h = D.price
            if nxt[0] < g and not (nxt == (pos[q], True) and h == _K(q)):
                donor = direct(pos[q], C.level)
                attach(h, source, donor, nxt)

        def write(i, C):
            # 跨段时若遇到返回，先写实首点。后继段由收费串最后一个点承载。
            x = None
            buf = []
            for d, D in enumerate(C.stages):
                a = tuple(pos[p] for p in D.parents)
                q = pos[D.owner] if D.owner >= 0 else -1
                buf.append((a, q))
                if d < C.level and not D.plain_delta:
                    _need(D.extra[-1][1] == DELTA, "跨段交回缺少 Δ")
                    u = put(buf)
                    if x is None:
                        x = u
                    if C.parents[0] == D.owner and not D.full:
                        attach(D.price, i, u, (u, False))
                    for k, (j, h) in enumerate(D.extra):
                        if pos[j] < out[u][-1][1]:
                            u = auxiliary(u, pos[j])
                        if h == DELTA:
                            break
                        if not h:
                            u = direct(u, d, pos[D.extra[k + 1][0]])
                        else:
                            up = direct(u, d)
                            attach(h, i, up, (up, False))
                            u = up
                    buf = list(out.pop())
            z = put(buf)
            return (z if x is None else x), z

        for i in range(self.first, len(A)):
            C = rows[i]
            if C.private_root:
                pos[i] = auxiliary(pos[self.host])
                if C.ghost is not None:
                    x, z = write(i, C.ghost)
                    finish(i, z, C.ghost, True)
            else:
                pos[i], z = write(i, C)
                finish(i, z, C)


def read(raw):
    """用弱 ω-Y 独立回读每一段的行父和高父。"""
    answer = []
    for row in wy.rows(raw, check=False):
        seg = []
        a = []
        for h, q in row:
            if wy.degree(h):
                _need(len(h) == 2 and wy.degree(h) == 1, "出现次数高于一的地址")
                seg.append((tuple(a), q))
                a = []
            else:
                a.append(q)
        if a or not seg:
            seg.append((tuple(a), -1))
        answer.append(tuple(seg))
    return tuple(answer)


def decode(out):
    """按段从后往前累加实际父值。末段之后留一格值 1 给新的自由行。"""
    mass = []
    for col in out:
        stages = []
        u = 1
        for d in reversed(range(len(col))):
            low, q = col[d]
            if q >= 0:
                u += mass[q][d][-1]
            a = [u] * (len(low) + 1)
            for r in reversed(range(len(low))):
                a[r] = a[r + 1] + mass[low[r]][d][r]
            u = a[0]
            stages.append(tuple(a))
        mass.append(tuple(reversed(stages)) + ((1,),))
    return tuple(z[0][0] for z in mass)


def compile_rows(forest, *, check=True):
    """逐列返回 (普通父号向量, 本段高父号) 的有序元组，末段无高父时写 −1。"""
    if forest >= B_TOP:
        raise Unsupported("仅处理 (1,4) 以下的多高标段，端点请用 compile_bt")
    if check and not bt.reachable(B_TOP, forest):
        raise ValueError("输入不是标准 BT 式")
    out = []
    Frame(forest).emit(out)
    return tuple(out)


def compile_bt(forest, *, check=True):
    """输出原始 ω-Y 词。check 检查 BT 输入标准性与实际 Y 父表回读。"""
    if forest == B_TOP:
        return Y_TOP
    rows = compile_rows(forest, check=check)
    raw = decode(rows)
    if check:
        _need(read(raw) == rows, "原生行父未能回读多高标段")
    return raw
