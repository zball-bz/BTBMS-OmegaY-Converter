"""BT 全域直接反编译的实验实现。结果是原始 ω-Y 词。

行父回读只能验证实体词按要求生成。一般情形仍有反例，特别是非空开放
附高的同时借费，参见 reverse_all.md。不能用回读替代跨系统的等秩证明。
"""

from __future__ import annotations

from bisect import bisect_left, bisect_right
from dataclasses import dataclass

from full import embedding as emb
from full import weak_y as w
from low import static_norm as st

from . import reverse_multi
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

PROFILES = ("local", "split", "borrow")


def grade(t):
    """一枚附高开头的双宿主列数。"""
    d = 0
    while d < len(t) and t[d] == DELTA[0]:
        d += 1
    return d


def power(k):
    return DELTA * k


def anchor(q, k):
    return power(k) + _K(q)


def body(t):
    d = grade(t)
    return _map(t[d:], lambda e: (1, e[1] - d) if e[0] and e[1] > 0 else e)


def free_high(q, k):
    return w.extend((), q, k)


def degree(h):
    return w.degree(h)


@dataclass
class Event:
    h: tuple
    p: int
    u: tuple
    fee: tuple
    vec: tuple = ()


@dataclass
class Cell:
    rows: tuple
    stop: tuple = ()
    owner: int = -1
    extra: tuple = ()
    private: bool = False
    ghost: Cell | None = None

    def __post_init__(self):
        self.parents = tuple(r.p for r in self.rows)
        self.first = self.parents[0] if self.parents else -1
        self.main = bool(self.stop) and self.first == self.owner
        self.price = self.rows[-1].fee if self.main else ()
        self.full = bool(self.extra) and self.extra[0][0] == self.owner

        self.base = self.rows[-1].u if self.rows else ()
        self.records = {r.h: r for r in self.rows}
        self.real = tuple(r.h for r in self.rows) + ((self.stop,) if self.stop else ())


def next_position(c, j, h):
    """取严格高于 h 的第一个可用位置，并给出它紧靠的实标。"""
    k = bisect_right(c.real, h)
    if k == len(c.real):
        v = free_high(j, h[0][2] + int(len(h) == 2) if h and h[0][1] == j else 0)
        return v, ()
    t = c.real[k]
    for d in range(degree(t)):
        v = w.extend(t, j, d)
        if v > h:
            return v, t
    return t, ()


def charge(u, vec):
    for e in vec:
        u = st.rise(u, e)
    return u


def vector(j, k):
    return tuple(anchor(j, d) for d in range(k, -1, -1))


def leading(u, w):
    a = 0
    while a < len(u) and u[a] == w[a]:
        a += 1
    return w[a]


def read_cell(c, before, profile, ghost=False, terminal=False):
    x = len(c)
    U = st.top(c)
    u = ()
    h = ()
    rows = []
    extra = []
    stop = ()
    q = -1
    fixed = None
    # 相同前缀的自由行可能一次用完整个下降键串。
    while u < U:
        j = max(i for i, r in enumerate(c) if r > u)
        r = c[j]
        C = before[j]
        a, v = next_position(C, j, h)
        d = degree(a)
        free = w.root(a) == j
        floor = st.rise(u, power(d))
        nominal = (power(d),)
        bound = anchor(j, d)
        if free and v and v == C.stop:
            _need(C.full, "未饱和点没有所需的自由位置")
            b = C.extra[0][1]
            if grade(b) == d:
                bound = b
        if free:
            if d == 0:
                b = leading(u, r)
                k = grade(b) - int(not body(b))
                if v:
                    k = min(k, degree(v) - 1)
                thin = k > 0 and charge(u, vector(j, k)) > r
                if thin:
                    k -= 1
                if k > 0 or (thin and profile == "local"):
                    nominal = (
                        (power(k + 1),) if thin and profile == "local" else ()
                    ) + vector(j, k)
                    fixed = (a[:-2], j, k)
                    z = charge(u, nominal)
                else:
                    fixed = None
                    z = min(r, st.rise(u, bound))
                    nominal = (z[-1],)
            elif fixed and (a[:-2], j) == fixed[:2] and d <= fixed[2]:
                z = floor
            else:
                z = min(r, st.rise(u, bound))
                nominal = (z[-1],)
        elif a == C.stop:
            z = floor
        else:
            nominal = C.records[a].vec or (C.records[a].fee,)
            z = charge(u, nominal)
        paid = (
            any(
                before[i].first == w.root(a)
                and c[i]
                and a in before[i].records
                and before[i].records[a].fee == power(d)
                for i in range(w.root(a) + 1, x)
            )
            if d
            else False
        )
        if d and (r[: len(floor)] == floor or paid) and r >= floor:
            z = floor
            nominal = (power(d),)
        _need(a > h, "行地址未严格增加")
        if d and (r < floor or (r == floor == U and not paid) or not free and r < z):
            stop = a
            q = j
            if rows and rows[-1].p == rows[0].p == w.root(h) and (body(rows[-1].fee)):
                q = rows[0].p
                stop = next_position(before[q], q, h)[0]
            while u < U:
                p = max(i for i, r in enumerate(c) if r > u)
                r = c[p]
                m = 0
                while m < len(u) and u[m] == r[m]:
                    m += 1
                extra.extend((p, a0) for a0 in r[m:])
                u = r
            break
        if (
            (
                profile == "borrow"
                or (
                    profile == "local"
                    and (ghost or terminal)
                    and (not v or degree(v) > grade(r[-1]))
                )
            )
            and not d
            and free
            and r == U
            and rows
            and rows[0].p != j
            and grade(r[-1])
            and body(r[-1])
            and body(r[-1]) <= _K(j)
            and st.rise(u, r[-1]) == r
            and any(
                c[i] and before[i].first == j and a in before[i].records
                for i in range(j + 1, x)
            )
        ):
            z = r
            nominal = (r[-1],)
        if (
            not d
            and not free
            and z > r
            and r == U
            and body(r[-1])
            and st.rise(u, r[-1]) == r
        ):
            z = r
            nominal = (r[-1],)
        if z > r and r == U == floor:
            z = floor
            nominal = (power(d),)
        _need(z <= r and z > u and charge(u, nominal) == z, "实际价格无法补齐下一行")
        f = nominal[0]
        ev = Event(a, j, z, f, nominal)
        rows.append(ev)
        h = a
        u = z
    if (
        rows
        and not stop
        and rows[-1].p == rows[0].p == w.root(h)
        and body(rows[-1].fee)
    ):
        q = rows[0].p
        stop = next_position(before[q], q, h)[0]
    C = Cell(tuple(rows), stop, q, tuple(extra))
    return C


def demands(A, i, profile):
    for x in range(i + 1, len(A)):
        if A[x][i] <= ONE:
            continue
        cap = A[st.child(A, x, i)][i]
        for p in range(i, x):
            z = A[x][p]
            if not z or z > A[x][i] or (p != i and A[p][i] < z):
                continue
            term = z == st.top(A[x]) and bool(body(z[-1]))
            if (
                term
                and next((q for q in reversed(range(x)) if A[x][q] == z), i) > i
                and grade(z[-1])
            ):
                continue
            yield z, cap, False, term
        for _, e in st.parents((A[x],))[0]:
            if not e or len(e[0]) == 1 or e == _K(e[0][1][0][1]):
                continue
            for p, z in _requirements(e, x):
                if p < i or p > i and A[p][i] < z:
                    continue
                if (
                    grade(z[-1])
                    and body(z[-1])
                    and (
                        profile == "borrow"
                        or (profile == "local" and grade(e) and p == i)
                    )
                ):
                    continue
                yield z, cap, True, False


def splitpoint(A, i, C, profile):
    if not C.stop and C.base < TWO:
        return C.base + ONE
    if C.stop and not C.full:
        return ONE
    reqs = list(demands(A, i, profile))

    def bound(u, d, F, force=False):
        low = st.rise(u, power(d))
        high = st.rise(u, F)
        best = high
        for z, cap, need_ok, term in reqs:
            if not low <= z < best:
                continue
            if (
                profile == "local"
                and term
                and (d == 0 or grade(z[-1]) == d)
                and st.rise(u, z[-1]) == z
            ):
                continue
            if need_ok and not _permit(A, i, z):
                continue
            t = _first_above(z, u)
            if t < cap:
                best = t
        return best if force or best < high else None

    u = ()
    for r in C.rows:
        h = r.h
        for d in range(degree(h)):
            z = bound(u, d, anchor(i, d))
            if z:
                return z
            u = st.rise(u, anchor(i, d))
        u = r.u
    if C.stop:
        h = C.stop
        F = C.extra[0][1]
        dmax = degree(h)
        for d in range(dmax):
            b = F if grade(F) == d else anchor(i, d)
            z = bound(u, d, b, grade(F) == d)
            if z:
                return z
            u = st.rise(u, b)
        u = st.rise(u, power(dmax))
    order = max((grade(e) for z, cap, _, _ in reqs for e in z), default=0) + 1
    baseline = u
    for d in range(order):
        if profile != "borrow" and d and (power(d),) > baseline:
            x = next((x for x in range(i + 1, len(A)) if A[x][i] > (power(d),)), None)
            if x is None:
                return (power(d),)
            a = A[x][i]
            if profile == "split" or not (a and grade(a[0]) >= d and i in _names(a[0])):
                return (power(d),)
        z = bound(u, d, anchor(i, d))
        if z:
            return z
        u = st.rise(u, anchor(i, d))
    return None


class Frame:
    def __init__(self, g, outer=None, host=-1, profile="local", limit=None):
        self.profile = profile
        self.limit = limit
        self.first = host + 1
        self.host = host
        self.depth = _depth(g)
        self.cells = [] if outer is None else outer.cells[: self.first]
        pre = () if outer is None else st.parents(outer.A[: self.first])
        self.A = st.rows(pre + _encode(g, self.first))
        i = self.first
        while i < len(self.A):
            _need(limit is None or len(self.A) <= limit, "分列超出本次预算")
            c = self.A[i]
            if outer is not None and c[host] and not any(c[self.first :]):
                main = self.cells[host]
                R = Cell(
                    (Event(main.rows[0].h, host, ONE, ()),), (), main.owner, (), True
                )
                self.cells.append(R)
                self.A, split = _split(self.A, i, ONE)
                if not split and st.top(c) > ONE:
                    R.ghost = read_cell(c + (ONE,), self.cells, profile, True)
            else:
                R = read_cell(
                    c,
                    self.cells,
                    profile,
                    terminal=i + 1 == len(self.A) or not self.A[i + 1][i],
                )
                if profile == "local" and R.main and R.full and not body(R.price):
                    R.price = anchor(R.owner, degree(R.stop) - 1)
                self.cells.append(R)
                s = splitpoint(self.A, i, R, profile)
                if s:
                    self.A, _ = _split(self.A, i, s)
            i += 1

    def emit(self, out, placed=None, following=(-1, False)):
        pos = {} if placed is None else dict(placed)
        A, rows = self.A, self.cells

        def move(h):
            return tuple((0, pos[p], d) for _, p, d in h[:-1]) + (w.END,) if h else ()

        def put(z):
            x = len(out)
            _need(self.limit is None or x < self.limit, "实体数超出本次预算")
            out.append(tuple(z))
            return x

        def aux(x, payer=None):
            z = list(out[x])
            h, _ = z[0]
            z[0] = (h, x)
            if payer is not None:
                z[-1] = (z[-1][0], payer)
            return put(z)

        def ordinary(p):
            a = ()
            z = []
            for q in p:
                a = successor(out[q], q, a)
                z.append((a, q))
            return put(z)

        def full(x, g, payer=None):
            _need(w.root(g) <= x, "满接的末根越过付款父")
            a = ()
            z = []
            while a < g:
                b = successor(out[x], x, a)
                _need(b > a, "满接位置没有增加")
                _need(b <= g, "满接跳过了所需高标")
                z.append((b, x))
                a = b
            if payer is not None:
                z[-1] = (z[-1][0], payer)
            return put(z)

        def next_of(i, key):
            if i + 1 == len(A):
                return following
            D = rows[i + 1]
            if D.first < 0:
                return (-1, False)
            return pos[D.first], bool(
                D.full and D.main or any(r.h > key and r.p == D.first for r in D.rows)
            )

        def attach(h, i, x, next_position, home=None):
            # 使用逻辑宿主恢复绝对名字，随后用实体号重挂私段。
            if h == DELTA:
                root = aux(x)
                ordinary((root, out[x][-1][1] if home is None else home))
            elif len(h[0]) > 1 and h == _K(h[0][1][0][1]):
                root = aux(x)
                ordinary((root, pos[h[0][1][0][1]]))
            elif next(_names(h), None) is not None:
                _need(_depth(h) < self.depth, "附高深度没有下降")
                child = Frame(
                    _unquote(h, i),
                    outer=self,
                    host=i,
                    profile=self.profile,
                    limit=self.limit,
                )
                pre = {k: v for k, v in pos.items() if k < i}
                pre[i] = x
                child.emit(out, pre, next_position)
            else:
                old = _unquote(h, 0)
                child = tuple(
                    () if c == ((0, ()),) else _map((c,), lambda p: p - 1)[0]
                    for c in old
                )
                if not any(child):
                    for _ in range(len(child) - 1):
                        aux(x)
                else:
                    _need(_depth(child) < self.depth, "自足高度的深度没有下降")
                    inner = []
                    Frame(child, profile=self.profile, limit=self.limit).emit(inner)
                    offset = len(out)
                    for row in inner:
                        if not row:
                            aux(x)
                        else:
                            seq = [(w.moved(h, 0, offset), offset + p) for h, p in row]
                            seq[0] = (
                                successor(out[seq[0][1]], seq[0][1], ()),
                                seq[0][1],
                            )
                            put(seq)

        def reusable(i):
            C = rows[i]
            protect = (
                C.main
                and body(C.price) == _K(C.owner)
                and C.owner != w.root(C.stop)
                and bool(C.extra)
            )
            return protect or (i + 1 < len(A) and bool(A[i + 1][i]))

        def supply(i, x, C, next_position, ghost):
            rem = C.extra
            p, h = rem[0]
            q = C.owner
            g = move(C.stop)
            home = x
            if (
                not ghost
                and i + 1 < len(A)
                and h == power(degree(C.stop))
                and len(rem) == 1
                and A[i + 1][i] > st.rise(C.base, h)
            ):
                return
            if not ghost and i + 1 < len(A) and reusable(i + 1):
                D = rows[i + 1]
                if p < q:
                    if (
                        D.owner == p
                        and D.parents == (i,) + C.parents[1:]
                        and D.extra == rem
                    ):
                        return
                elif (
                    D.parents
                    and all(a == i for a in D.parents)
                    and D.stop
                    and (
                        self.profile != "local"
                        or D.rows[-1].h >= w.extend(C.stop, i, 0)
                    )
                ):
                    if (
                        h == power(degree(C.stop))
                        and D.owner == i
                        and D.stop == C.stop
                        and body(D.price) == _K(i)
                    ):
                        return
                    if (
                        h
                        and D.owner == i
                        and D.price == h
                        and D.extra == rem[1:]
                        and degree(D.stop) == grade(h) + 1
                    ):
                        return
                    if (
                        not h
                        and len(rem) > 1
                        and D.owner == rem[1][0]
                        and D.extra == rem[1:]
                    ):
                        return
            if (
                C.main
                and C.full
                and rem == ((q, ()),)
                and (ghost or i + 1 == len(A) or A[i + 1][i] <= ONE)
            ):
                attach(DELTA, i, x, next_position)
                aux(x)
                return
            while rem:
                p, h = rem[0]
                if pos[p] < out[x][-1][1]:
                    if home == x:
                        home = len(out)
                    x = aux(x, pos[p])
                    continue
                _need(pos[p] == out[x][-1][1], "上父结余不能转交")
                rem = rem[1:]
                d = grade(h)
                k = body(h)
                if d > degree(g):
                    while d > degree(g):
                        g = successor(out[pos[p]], pos[p], g)
                        out[x] += ((g, pos[p]),)
                if k:
                    top = g if d + 1 == degree(g) else w.extend(g, x, d + 1)
                    x = full(x, top)
                    g = top
                    attach(k, i, x, (x, False) if rem else next_position, home)
                elif d == degree(g):
                    if rem:
                        j = pos[rem[0][0]]
                        g = successor(out[j], j, g)
                        out[x] += ((g, j),)
                        if not degree(g):
                            rem = rem[1:]
                        continue
                    x = full(x, g)
                    attach(DELTA, i, x, next_position, home)
                elif rem:
                    y = full(x, w.extend(g, x, d))
                    tt = pos[rem[0][0]]
                    b = successor(out[tt], tt, out[y][-1][0])
                    g = b
                    out[y] += ((g, tt),)
                    x = y

        def write(i, C):
            z = [(move(r.h), pos[r.p]) for r in C.rows]
            if C.stop:
                z.append((move(C.stop), pos[C.owner]))
            return put(z)

        def finish(i, x, C, ghost=False):
            last = C.rows[-1] if C.rows else None
            next_position = next_of(i, last.h if last else ())
            if C.main and not C.full:
                attach(
                    body(C.price) or _K(C.owner),
                    i,
                    x,
                    (x, False) if C.extra else next_position,
                )
            if C.stop:
                if C.extra:
                    supply(i, x, C, next_position, ghost)
                return
            if last is None or not body(last.fee):
                return
            j = w.root(last.h)
            source = st.child(A, i, j)
            g = pos[source]
            while out[g] and out[g][0][1] > pos[j]:
                g = out[g][0][1]
            k = body(last.fee)
            if next_position[0] < g and not (
                next_position == (pos[j], True)
                and k == _K(j)
                and not (len(last.vec) == 1 and grade(last.fee) and not degree(last.h))
            ):
                a = successor(out[pos[j]], pos[j], move(last.h))
                while degree(a) <= grade(last.fee):
                    a = successor(out[pos[j]], pos[j], a)
                donor = full(pos[j], a)
                attach(k, source, donor, next_position)

        for i in range(self.first, len(A)):
            C = rows[i]
            if C.private:
                pos[i] = aux(pos[self.host])
                if C.ghost is not None:
                    finish(i, write(i, C.ghost), C.ghost, True)
            else:
                pos[i] = write(i, C)
                finish(i, pos[i], C)


def successor(row, q, h):
    for g, _ in row:
        if g <= h:
            continue
        for d in range(degree(g)):
            v = w.extend(g, q, d)
            if v > h:
                return v
        return g
    return free_high(q, h[0][2] + int(len(h) == 2) if h and h[0][1] == q else 0)


def decode(out):
    """按每个地址的最近付款父在事前的数值，从末行倒算。"""
    keys = []
    pre = []
    y = []
    for row in out:
        u = 1
        z = [1]
        for h, p in reversed(row):
            j = bisect_left(keys[p], h)
            u += pre[p][j]
            z.append(u)
        keys.append(tuple(h for h, p in row))
        pre.append(tuple(reversed(z)))
        y.append(u)
    return tuple(y)


def compile_rows(forest, *, check=True, profile="local", max_columns=None):
    """尝试给出逐列 (地址, 最近父) 实行。仅用 BT 和 ω-Y 的原生表示。"""
    if profile not in PROFILES:
        raise ValueError("未知分点策略")
    if check and not emb.bt_standard(forest):
        raise ValueError("需要严格低于总上界的标准 BT 词")
    if forest <= reverse_multi.B_TOP:
        raw = reverse_multi.compile_bt(forest, check=check)
        return w.rows(raw, check=False)
    try:
        frame = Frame(forest, profile=profile, limit=max_columns)
        out = []
        frame.emit(out)
        rows = tuple(out)
        if check:
            raw = decode(rows)
            _need(w.rows(raw, check=False) == rows, "原生地址及父号回读失败")
        return rows
    except Unsupported:
        raise
    except (KeyError, ValueError, IndexError) as exc:
        raise Unsupported("未能在给定父表中恢复全部行") from exc


def compile_bt(forest, *, check=True, profile="local", max_columns=None):
    """尝试直接写出原始词。未验证它与输入的跨系统秩相等。"""
    return decode(
        compile_rows(forest, check=check, profile=profile, max_columns=max_columns)
    )


def candidates(forest, *, check=True, max_columns=None):
    """枚举三种分点规则得到的不同原始词，不使用正向求价。"""
    if check and not emb.bt_standard(forest):
        raise ValueError("需要严格低于总上界的标准 BT 词")
    seen = set()
    for profile in PROFILES:
        try:
            raw = compile_bt(
                forest, check=check, profile=profile, max_columns=max_columns
            )
        except Unsupported:
            continue
        if raw not in seen:
            seen.add(raw)
            yield raw
        if forest <= reverse_multi.B_TOP:
            break
