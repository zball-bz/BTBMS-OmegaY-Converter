"""从带外名的 BT 父表尝试直接编译同秩原始 ω-Y。详见 reverse_open.md。

这是候选算法。输出仍须独立作原生 ω-Y 标准化。没有调用正向定价、水平
标准化或逆向搜索。内部编号为零基，输入语法同 low.native_bt。
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from full import weak_y as wy
from low import native_bt as bt
from low import static_norm as st

BOUND = bt.parse_bt("(0)(1^(2,1),1^(2))")
ENDPOINT = (1, 3, 8)
ONE = st.ONE
TWO = ONE * 2
SELF = (1, 0)


class Unsupported(ValueError):
    """未能构造合格原始式。"""


def _need(ok, reason):
    if not ok:
        raise Unsupported(reason)


def _map(tree, fn):
    return tuple(tuple((fn(p), _map(h, fn)) for p, h in c) for c in tree)


@lru_cache(maxsize=65536)
def _quote(tree, x):
    # 宿主 x 属于相对区。更深的高度仍以同一个 x 作分界。
    return _map(tree, lambda p: (1, p - x) if p >= x else (0, p))


def _unquote(tree, x):
    return _map(tree, lambda p: x + p[1] if p[0] else p[1])


def _K(p):
    return (((SELF, ()), ((0, p), ())),)


def _names(e):
    for c in e:
        for (local, p), h in c:
            if not local:
                yield p
            yield from _names(h)


def _encode(g, base=0):
    return tuple(tuple((p, _quote(h, x)) for p, h in c) for x, c in enumerate(g, base))


@lru_cache(maxsize=65536)
def _move(w, a):
    return tuple(
        _map(e, lambda p: (0, p[1] + 1) if not p[0] and p[1] >= a else p) for e in w
    )


def _gap(e, a, s):
    """在 e 的最后原子恰是移前旧名 a 时，作真实查询。"""
    if not e:
        return False
    k = e
    while k[-1][-1][1]:
        k = k[-1][-1][1]
    if k[-1][-1][0] != (0, a):
        return False
    x = max(_names(e)) + 1
    k = _unquote(e, x)
    while True:
        x += len(k)
        c = k[-1]
        if not c[-1][1]:
            break
        k = c[-1][1]
    query = ()
    for _, h in c[:-1]:
        query = st.rise(query, _quote(h, x))
    return s > query


def _old_last(e, a):
    c = e[-1]
    p, h = c[-1]
    last = (p, _old_last(h, a)) if h else ((0, a), ())
    return e[:-1] + (c[:-1] + (last,),)


def _split(A, a, s):
    """克隆 a，把超过 s 的孩子树移交新点。旧后段按独立粘接处理。"""
    end = st.end(A, a, s)
    if end <= a:
        return A, False
    _need(s < (_K(a),) or s >= (DELTA,), "不能在自己的活动名上分列")
    v = a + 1
    out = list(A[:v])
    out.append(A[a] + (s,))
    for j in range(v, end + 1):
        c = A[j]
        moved = tuple(_move(w, a) for w in c)
        after = moved[:a] + (min(s, moved[a]),) + moved[a:]
        if j == end:
            r, k = st.winner(c)
            if _gap(moved[r][-1], v, s):
                m = moved[r]
                q = m[:-1] + (_old_last(m[-1], a),)
                h = r if r < a else r + 1
                out.append(st.clip(out[h], q) + (q,) + after[h + 1 :])
                continue
            if r == a and k <= s and st.is_successor(k):
                m = moved[r]
                out.append(st.clip(A[a], m) + (m, m[:-1]) + after[a + 2 :])
                continue
        out.append(after)
    for c in A[end + 1 :]:
        moved = tuple(_move(w, end + 1) for w in c)
        out.append(moved[: end + 1] + ((),) + moved[end + 1 :])
    return tuple(out), True


I = (((SELF, ()),),)
EXTENDED_BOUND = bt.parse_bt("(0)(1^(2,1),1^(2))(2^(3,1),2^(3))(3)")
EXTENDED_ENDPOINT = (1, 3, 8, 9)
LATER_BOUND = bt.parse_bt("(0)(1^(2,1),1^(2),1)")
LATER_ENDPOINT = (1, 3, 8, 9, 2, 5, 13, 20)
SERIES_BOUND = bt.parse_bt("(0)(1^(2,1),1^(2)(3))")
SERIES_ENDPOINT = (1, 3, 8, 9, 2, 5, 13, 21, 22)
PROTECTED_BOUND = bt.parse_bt("(0)(1^(2,1),1^(2,1))")
PROTECTED_ENDPOINT = (1, 3, 8, 9, 2, 5, 13, 21, 23)
MIXED_BOUND = bt.parse_bt("(0)(1^(2,1^(3,1),1))")
MIXED_ENDPOINT = (1, 3, 8, 9, 2, 5, 13, 21, 24)
SELF_BOUND = bt.parse_bt("(0)(1^(2,2))")
DELTA = (((SELF, ()), (SELF, ())),)
LIFT_BOUND = bt.parse_bt("(0)(1^(2,2))(2^(3,2),2)")
JUMP_BOUND = bt.parse_bt("(0)(1^(2,2),1)")
POST_BOUND = bt.parse_bt("(0)(1^(2,2),1^(2))")


@lru_cache(maxsize=32768)
def _requirements(e, x):
    """附高内的显式外号查询与沿内父链继承的截面。"""
    requested = set()

    def walk(g, rows):
        for c in g:
            j = len(rows)
            col = [()] * j
            w = ()
            for p, h in c:
                w = st.rise(w, _quote(h, j))
                col[p] = w
                for k, old in enumerate(rows[p]):
                    col[k] = max(col[k], min(w, old))
                if h:
                    walk(h, rows + [tuple(col)])
                if p < x:
                    requested.add((p, w))
            requested.update((p, v) for p, v in enumerate(col[:x]) if v > TWO)
            # 同一外分量可能被更高的另一条路覆盖，仍需保留内部链的中间断点。
            for k in range(x + 1, j):
                v = col[k]
                if v > TWO:
                    requested.update((a, v) for a in range(x) if rows[k][a] >= v)
            rows.append(tuple(col))

    walk(_unquote(e, x), [((),) * j for j in range(x + 1)])
    return tuple(requested)


def _permit(A, i, w):
    return all(p == i or (p < i and A[i][p] > ONE) for e in w for p in _names(e))


def _first_above(w, old):
    j = 1
    while w[:j] <= old:
        j += 1
    return w[:j]


def _cut(A, i):
    """只在同一孩子分枝内确实有中间要求时分列。"""
    old = st.top(A[i])
    if old < TWO:
        return old + ONE
    ceiling = (_K(i),)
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
    return best if best < ceiling else None


@dataclass
class _Cell:
    parents: tuple
    owner: int
    extra: tuple
    levels: tuple
    roots: tuple
    private_root: bool = False
    ghost: _Cell | None = None

    @property
    def main(self):
        return self.owner >= 0 and self.parents[0] == self.owner

    @property
    def price(self):
        return self.levels[-1][-1] if self.main else ()

    @property
    def full(self):
        return bool(self.extra) and self.extra[0][0] == self.owner


def _lower(c, before):
    """按最右响应写普通行。结余保留每一笔的实际付款父。"""
    total = st.top(c)
    parents = []
    levels = [()]
    roots = []
    extra = []
    while levels[-1] < total:
        u = levels[-1]
        r = len(parents)
        j = max(i for i, w in enumerate(c) if w > u)
        w = c[j]
        source = before[j]
        if r < len(source.parents):
            _need(source.levels[r] == u, "先前的普通行没有对齐")
            z = source.levels[r + 1]
            name = source.roots[r]
            if z > w and w == total and w == u + ONE:
                # 一条有价的低行在当前末点恰好失活。
                z = w
            _need(z <= w, "缺少被跨过的较低分点")
        elif r == len(source.parents):
            _need(source.levels[-1] == u, "父列末价没有对齐")
            name = j
            if source.owner < 0:
                z = min(w, (_K(j),))
            else:
                _need(source.full, "非饱和高列的普通行用尽")
                z = u + ONE
                h = source.extra[0][1]
                if h and w > z:
                    z = min(w, st.rise(u, _K(j) if h == DELTA else h))
                _need(z == w or z == (_K(j),), "复合行越过允许的末价")
            _need(z > u and st.rise(u, z[-1]) == z, "一条低行不能补齐差额")
        else:
            while u < total:
                j = max(i for i, w in enumerate(c) if w > u)
                w = c[j]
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
    if (
        parents
        and parents[0] == parents[-1]
        and levels[-1][-1]
        and len(parents) == len(before[parents[0]].parents) + 1
    ):
        owner = parents[0]
    elif extra:
        owner = extra[0][0]
    return _Cell(tuple(parents), owner, tuple(extra), tuple(levels), tuple(roots))


def _eta_cut(A, i, C):
    # 首笔正结余给出这一行可供的最高价。同一枝内的中间要求须先搭好。
    u = C.levels[-1]
    s = st.rise(u, _K(i) if C.extra[0][1] == DELTA else C.extra[0][1])
    for x in range(i + 1, len(A)):
        if A[x][i] <= u:
            continue
        boundary = A[st.child(A, x, i)][i]
        for p in range(i, x):
            w = A[x][p]
            if not u < w < s or w > A[x][i] or (p != i and A[p][i] < w):
                continue
            step = _first_above(w, u)
            if step < boundary:
                s = step
        # 内层可能只在隐式路径上需要较低的复合价格。
        for _, e in st.parents((A[x],))[0]:
            if not e or len(e[0]) == 1 or e == _K(e[0][1][0][1]):
                continue
            for p, w in _requirements(e, x):
                if p < i or not u < w < s or (p > i and A[p][i] < w):
                    continue
                if _permit(A, i, w):
                    step = _first_above(w, u)
                    if step < boundary:
                        s = step
    return s


def _depth(g):
    return 1 + max((_depth(h) for c in g for _, h in c if h), default=0)


class _Frame:
    """一层价格森林。对带早名的内层，保留调用者到主列的真实前缀。"""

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
                # 副列先只开放第一行。额外的混合首孩子按下方引用决定显隐。
                main = self.cells[host]
                root = _Cell(
                    (host,),
                    main.owner,
                    (),
                    ((), ONE),
                    (main.roots[0],),
                    True,
                )
                self.cells.append(root)
                self.A, split = _split(self.A, i, ONE)
                if not split and st.top(c) > ONE:
                    root.ghost = _lower(c + (ONE,), self.cells)
            else:
                C = _lower(c, self.cells)
                self.cells.append(C)
                if C.owner < 0:
                    s = _cut(self.A, i)
                elif not C.full:
                    s = ONE
                elif not C.extra[0][1]:
                    s = C.levels[-1] + ONE
                else:
                    s = _eta_cut(self.A, i, C)
                if s and s < (_K(i),):
                    self.A, _ = _split(self.A, i, s)
                else:
                    # 无高标列的首个后段分点是 Δ。带高标列则先供完
                    # 已有后行，再多开一行。只有强孩子越过分点才插列。
                    t = int(C.owner >= 0)
                    for z, (_, h) in enumerate(C.extra):
                        if h == DELTA:
                            _need(
                                all(not k for _, k in C.extra[z + 1 :]),
                                "Δ 后出现非裸费用",
                            )
                            t += len(C.extra) - 1 - z
                            break
                    self.A, _ = _split(self.A, i, (DELTA,) + ONE * t)
            i += 1

    def emit(self, out, placed=None, following=(-1, False)):
        pos = {} if placed is None else dict(placed)
        A, rows = self.A, self.cells

        def put(parents, payer=-1):
            x = len(out)
            root = -1 if payer < 0 else (out[payer][1] if out[payer][1] >= 0 else payer)
            out.append((tuple(parents), root, payer, ()))
            return x

        def auxiliary(x):
            return put((x,) + out[x][0][1:], out[x][2])

        def direct(x):
            return put((x,) * (len(out[x][0]) + 1), x)

        def next_of(i):
            if i + 1 == len(A):
                return following
            C = rows[i + 1]
            return (pos[C.parents[0]], C.main and C.full) if C.parents else (-1, False)

        def attach(h, i, x, nxt, home=None):
            if h == DELTA:
                root = auxiliary(x)
                put((root, out[x][2] if home is None else home))
            elif len(h[0]) > 1 and h == _K(h[0][1][0][1]):
                root = auxiliary(x)
                put((root, pos[h[0][1][0][1]]))
            elif next(_names(h), None) is not None:
                _need(_depth(h) < self.depth, "开放附高没有下降到真子层")
                child = _Frame(_unquote(h, i), outer=self, host=i)
                prefix = {k: v for k, v in pos.items() if k < i}
                prefix[i] = x
                child.emit(out, prefix, nxt)
            else:
                H = _unquote(h, 0)
                child = tuple(
                    () if c == ((0, ()),) else _map((c,), lambda p: p - 1)[0] for c in H
                )
                if not any(child):
                    for _ in range(len(child) - 1):
                        auxiliary(x)
                else:
                    _need(_depth(child) < self.depth, "自足附高没有下降到真子层")
                    inner = []
                    _Frame(child).emit(inner)
                    offset = len(out)
                    for c, _, q, post in inner:
                        if not c:
                            auxiliary(x)
                        else:
                            put(
                                tuple(offset + p for p in c),
                                offset + q if q >= 0 else -1,
                            )
                            out[-1] = out[-1][:3] + (tuple(offset + p for p in post),)

        def reusable(i):
            C = rows[i]
            # 有余费的自名共享点自身也保留，未必已有底孩子。
            protected = (
                C.main
                and C.price == _K(C.owner)
                and rows[C.owner].owner >= 0
                and bool(C.extra)
            )
            return protected or (i + 1 < len(A) and bool(A[i + 1][i]))

        def supply(i, x, C, nxt, ghost):
            home = x
            tail = C.extra
            p, h = tail[0]
            q = C.owner
            # 即使后点是一枚实叶，直付的第一条后行也能给 x 供足 Δ。
            if not ghost and i + 1 < len(A) and h == DELTA and len(tail) == 1:
                D = rows[i + 1]
                if D.owner == i and D.main and D.extra == ((i, DELTA), (i, ())):
                    return
            if (
                not ghost
                and i + 1 < len(A)
                and reusable(i + 1)
                and not (h == DELTA and len(tail) > 1)
            ):
                # 下一真实点若恰为所需的有后文的连线后点，就不另造消隐串。
                D = rows[i + 1]
                if p < q:
                    if (
                        D.owner == p
                        and D.parents == (i,) + C.parents[1:]
                        and D.extra == tail
                    ):
                        return
                elif D.parents == (i,) * (len(C.parents) + 1):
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
                # M,W,M 只用于没有强孩子的单裸饱和。
                attach(DELTA, i, x, nxt)
                auxiliary(x)
                return
            while tail:
                p, h = tail[0]
                if pos[p] < out[x][2]:
                    # 先返回较早的高父，保留这一笔到返回后再付。
                    if home == x:
                        home = len(out)
                    x = put((x,) + out[x][0][1:], pos[p])
                    continue
                _need(pos[p] == out[x][2], "结余不能沿高父链返回")
                tail = tail[1:]
                if h == DELTA and tail:
                    _need(all(not cost for _, cost in tail), "非裸费用不能写入后行")
                    out[x] = out[x][:3] + (tuple(pos[j] for j, _ in tail),)
                    return
                if h:
                    x = direct(x)
                    attach(h, i, x, (x, False) if tail else nxt, home)
                elif tail:
                    x = put((x,) * (len(out[x][0]) + 1), pos[tail[0][0]])

        def finish(i, x, C, ghost=False):
            nxt = next_of(i)
            if C.main and not C.full:
                attach(C.price, i, x, (x, False) if C.extra else nxt)
            if C.owner >= 0:
                if C.extra:
                    supply(i, x, C, nxt, ghost)
                return
            if not C.parents or not C.levels[-1][-1]:
                return
            q = C.roots[-1]
            source = st.child(A, i, q)
            _need(rows[source].owner == q, "最后一行没有相应的供价枝")
            g = pos[source]
            while out[g][0] and out[g][0][0] > pos[q]:
                g = out[g][0][0]
            h = C.levels[-1][-1]
            if nxt[0] < g and not (nxt == (pos[q], True) and h == _K(q)):
                donor = direct(pos[q])
                attach(h, source, donor, nxt)

        def write(C):
            return put(
                tuple(pos[p] for p in C.parents), pos[C.owner] if C.owner >= 0 else -1
            )

        for i in range(self.first, len(A)):
            C = rows[i]
            if C.private_root:
                pos[i] = auxiliary(pos[self.host])
                if C.ghost is not None:
                    finish(i, write(C.ghost), C.ghost, True)
            else:
                pos[i] = write(C)
                finish(i, pos[i], C)


def _read_rows(raw):
    out = []
    for row in wy.rows(raw, check=False):
        low = []
        post = []
        s = q = -1
        for h, r in row:
            if wy.degree(h):
                _need(s < 0 and wy.degree(h) == 1 and len(h) == 2, "回读发现额外高事件")
                s = wy.root(h)
                q = r
            elif s < 0:
                low.append(r)
            else:
                post.append(r)
        out.append((tuple(low), s, q, tuple(post)))
    return tuple(out)


def _decode(out):
    """行顶值从后行、上父付款、前行依次倒算。"""
    mass = []
    postmass = []
    y = []
    for low, s, q, post in out:
        t = [1] * (1 + len(post))
        for r in reversed(range(len(post))):
            t[r] = t[r + 1] + postmass[post[r]][r]
        postmass.append(t)
        a = t[0] + (mass[q][-1] if q >= 0 else 0)
        v = [a] * (len(low) + 1)
        for r in reversed(range(len(low))):
            v[r] = v[r + 1] + mass[low[r]][r]
        mass.append(v)
        y.append(v[0])
    return tuple(y)


def compile_events(forest, *, check=True):
    """尝试返回 (普通父号向量, 高事件根号, 高事件父号) 的元组。无高事件记 −1。"""
    if forest >= JUMP_BOUND:
        raise Unsupported("自 (1,3,9) 起允许高标后行，请改用 compile_rows")
    rows = compile_rows(forest, check=check)
    _need(all(not c[3] for c in rows), "三元格式无法表示后行")
    return tuple(c[:3] for c in rows)


def compile_rows(forest, *, check=True):
    """尝试返回 (高标前普通父, 高根, 高父, 高标后普通父)。无高标时两号记 −1。"""
    if forest == SELF_BOUND:
        return _read_rows((1, 2, 4, 9, 22, 35, 41))
    if forest == POST_BOUND:
        raise Unsupported("端点有两枚高标，请用 compile_bt 直接取数值")
    if forest > POST_BOUND:
        raise Unsupported("超出单高标候选区间")
    top = next(
        v
        for v in (
            EXTENDED_BOUND,
            LATER_BOUND,
            SERIES_BOUND,
            PROTECTED_BOUND,
            MIXED_BOUND,
            SELF_BOUND,
            LIFT_BOUND,
            JUMP_BOUND,
            POST_BOUND,
        )
        if forest <= v
    )
    if check and not bt.reachable(top, forest):
        raise ValueError("输入不是标准 BT 式")
    out = []
    _Frame(forest).emit(out)
    return tuple(out)


def compile_bt(forest, *, check=True):
    """输出原始词。check 检验输入标准性与父表回读，未判定跨系统等秩。"""
    if forest == POST_BOUND:
        return (1, 3, 10)
    rows = compile_rows(forest, check=check)
    raw = _decode(rows)
    if check:
        _need(_read_rows(raw) == rows, "ω-Y 父表回读不一致")
    return raw
