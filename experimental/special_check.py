"""主标记或最后一个叶副列向下展开，比较同父槽的任意次重复。"""

from __future__ import annotations

from dataclasses import dataclass

from full import weak_y as wy
from low.static_norm import rise, top

from . import frame
from . import open_price as op
from .activate import translate
from .alias_check import Unsupported, ensure
from .canonical_scope import fields
from .ladder import Y_TOP
from .ordinary_check import Inspect, direct_le


def append(col, p, h, n=1):
    if not n:
        return col
    j = len(col)
    while j and col[j - 1][0] == p and col[j - 1][1] < h:
        j -= 1
    return col[:j] + ((p, h),) * n


def word(col):
    w = ()
    for _, v in col:
        w = rise(w, v)
    return w


def shift(col, d, a):
    return tuple((p if p < a else p + d, h) for p, h in col)


@dataclass(frozen=True)
class Template:
    raw: tuple
    term: tuple
    anchor: int
    borrowed: bool
    second: bool
    base: tuple
    coefficient: tuple

    def width(self, n):
        return rise(word(self.base), self.coefficient) + (self.coefficient,) * (n - 1)

    def next_column(self, n):
        return append(self.base, self.raw[-1][-1][0], self.coefficient, n)

    def tile(self, idx, partial=False, offset=None):
        """完整块或未补接缝的上界。各指数使用外名及宿主相对偏移。"""
        a = self.anchor
        u = op.encode(self.raw)
        count = len(u) - a - 1 + int(self.borrowed) + int(self.second)
        d = count * idx if offset is None else offset
        parts = translate(self.raw[a + 1 : -1], a, d)
        out = list(op.encode(((),) * (a + 1 + d) + parts)[a + 1 + d :])
        if self.borrowed:
            out.append(shift(self.next_column(idx + 1), d, a))
        root = a + d
        if not partial or (self.second and not self.borrowed):
            out.append(tuple((root, h) for h in self.width(idx + 1)))
        if self.second and not partial:
            v = self.width(idx + 1)
            if not v[0]:
                v = v[1:]
            out.append(((root + len(out), ()),) + tuple((root, h) for h in v))
        return tuple(out)


def start(y, native=True, chain=()):
    A = frame.scene(Inspect, y, chain)
    t = len(y) - 1
    p = A.mark[t]
    ensure(p >= 0, "末尾没有高标")
    F = A.cover[t][p]
    second = t != F
    if second:
        ensure(
            A.parents[t][:2] == (F, p) and A.parents[t][-1] == p, "不是最后一个叶副列"
        )
    ensure(len(A.parents[t]) == len(A.parents[p]) + 1, "不是单列的低行插位")
    U = A.before
    mp = A.vis
    x = next(reversed(mp))
    ensure(
        x == F or x == F - 1 and F in A.hidden and A.mark[x] < 0,
        "高度不在外层或借宽位置不符",
    )
    ensure(
        p in mp and F in A.rates and A.rates[F][2] == A.N and not A.rates[F][1],
        "私段结尾",
    )
    frame.location(A, p)
    a = mp[p]
    z = len(U) - 1
    parent, high = U[-1][-1]
    ensure(high and high[-1] == ((z, ()),), "末高度不以单裸宿主结束")
    H = op.item(high, z)
    G = op.item(high[:-1], z)
    ensure(all(q < a or q >= z for q in fields(high)), "指数没有固定的早支撑")
    ensure(bool(G) == second, "副列及前一指数不符")
    ensure(
        A.names[x][-1] == p and A.price(x, len(A.names[x]) - 1) == A.rates[F][0],
        "末槽价来源不符",
    )
    Q = ()
    for j, r in enumerate(A.parents[x][:-1]):
        v = A.price(x, j)
        h = A._attach(((r, v),), z, mp)[0][1]
        Q = append(Q, mp[r], op.item(h, z))
    ensure(append(Q, parent, H) == op.encode(U)[-1], "前缀回读失败")
    B = frame.rows(U, A.base)
    ensure(word(Q) == top(B[a]), "前置行宽与原根不一致")
    ensure(not second or bool(Q), "首行不能为空")
    if x != F:
        g = rise(word(Q), H)
        ensure(
            any(
                B[z][j] and U[j] and all(v == a for v, _ in U[j]) and B[j][a] >= g
                for j in range(a + 1, z)
            ),
            "借宽前缺少可回退的早主列",
        )
    else:
        ensure(parent == a and all(q == a for q, h in Q), "主列不是恒父")
    S = frame.normal(A, native)
    t0 = len(S) - 1
    ensure(
        S[-1] and S[-1][-1][1] and S[-1][-1][1][-1] == ((t0, ()),),
        "标准化改变了特殊末尾",
    )
    return A, Template(U, S, a, x != F, second, Q, G)


def verify_tail(A, M, n=5):
    p = A.mark[-1]
    w = A.N - 1 - p
    a = M.anchor
    k = len(A.parents[p])
    P = frame.scene(Inspect, wy.step(A.y, n, check=False), A.protected)
    V = P.before
    m = P.vis
    ensure(set(P.rates) == P.main, "未经读取的主列")
    ensure(p in m and m[p] == a and V[: a + 1] == M.raw[: a + 1], "前缀变化")
    ensure(frame.valid(P), "实支语法失败")

    def tile(i):
        return -1 if i <= p else (i - p - 1) // w

    for i, (h, full, e) in frame.records(P).items():
        ensure(
            tile(e - 1) == tile(i)
            and all(t >= P.N or t <= P.mark[i] for t in fields(h)),
            "私段或外名越界",
        )
    for i, j in P.dependencies:
        if tile(j) not in {-1, tile(i)}:
            ensure(
                tile(j) < tile(i)
                and P.mark[j] in {p + u * w for u in range(tile(i))}
                and op.item(P._attach(((0, P.rates[j][0]),), P.N, m)[0][1], P.N)
                == M.coefficient,
                "不稳定的跨块引用",
            )
    b = op.encode(V)
    for s in range(n + 1):
        i = p + s * w
        ensure(i in m and P.mark[i] < 0, "普通接缝消失")
        pos = m[i] + 1
        end = (m[i + w] + 1) if s < n else len(V)
        row = M.tile(s, s == n, offset=m[i] - a)
        piece = b[pos:end]
        if s == 0 or s == n:
            ensure(
                len(piece) <= len(row),
                "两端块宽变化",
            )
            target = op.native(((),) * pos + row)[pos:]
            if not s and len(piece) < len(row):
                from .activated import compare

                base = list(range(pos))
                for j in m:
                    if i < j < i + w:
                        ensure(
                            j in A.vis or M.second and j == A.cover[-1][p],
                            "首块变价位置",
                        )
                        base.append(A.vis.get(j, pos + len(row) - 2))
                base.append(pos + len(row) - 1)
                ensure(
                    compare(V[:end], V[:pos] + target, tuple(base), A.base),
                    "首块收缩的上界",
                )
            else:
                ensure(direct_le(V[:end], V[:pos] + target), "首块或末体的上界")
        else:
            ensure(piece == row, "完整块的价格不符")
        if s < 3:
            continue
        varying = set()
        for j in range(i + 1, min(P.N, i + w + 1)):
            if i not in P.names[j]:
                continue
            run = P.names[j][k : k + s + 1]
            ensure(run == tuple(p + d * w for d in range(s + 1)), "主行位置")
            parent = P.parents[j][k]
            ensure(set(P.parents[j][k : k + s + 1]) == {parent}, "插行父号不一致")
            for u in range(s):
                H = P.price(j, k + u)
                ensure(
                    op.item(P._attach(((0, H),), P.N, m)[0][1], P.N) == M.coefficient,
                    "插行前价非固定",
                )
            if j not in P.methods:
                continue
            # 已由更大行吸收，或是一段恰好用来计数的末槽。
            later = []
            for u in range(k + s, len(P.parents[j])):
                if P.parents[j][u] != parent:
                    break
                H = P.price(j, u)
                later.append(op.item(P._attach(((0, H),), P.N, m)[0][1], P.N))
            if later and max(later) > M.coefficient:
                continue
            ensure(
                j in m
                and k + s + 1 == len(P.parents[j])
                and (
                    later == [M.coefficient]
                    or (s == n and len(later) == 1 and later[0] < M.coefficient)
                ),
                "保留的插行不在外层末段",
            )
            if P.mark[j] >= 0:
                ensure(not P.rate(P.cover[j][P.mark[j]])[1], "计数列另有裸尾")
            varying.add(m[j] - pos)
        expected = set(range(len(M.raw) - a - 2, len(row)))
        ensure(varying == expected, "可增长的末槽位置不符")
        if s == n:
            ensure(len(piece) == len(row) or not expected, "末体计数列缩短")
            for ii in expected:
                ensure(
                    piece[ii] == row[ii]
                    or (
                        piece[ii][:-1] == row[ii][:-1]
                        and piece[ii][-1][0] == row[ii][-1][0]
                        and piece[ii][-1][1] < row[ii][-1][1]
                    ),
                    "末体计数列不符",
                )
    return V


def check(y, *, native=True, chain=()):
    y = tuple(y)
    ensure(y and y < Y_TOP and y[-1] > 1 and wy.standard(y), "需要本段标准极限词")
    A, M = start(y, native, chain)
    verify_tail(A, M)
    return M


if __name__ == "__main__":
    import sys

    from low import parse_y, show_bt

    for s in sys.argv[1:]:
        try:
            v = check(parse_y(s))
            print(s, "→", show_bt(v.term), "借宽", v.borrowed, "末副列", v.second)
        except Unsupported as e:
            print("未覆盖", s, str(e))
