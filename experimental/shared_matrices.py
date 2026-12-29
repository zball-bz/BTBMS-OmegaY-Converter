"""多行共享段。本文只证像上的互译和正支夹逼，未证混合下支等秩。"""
from __future__ import annotations

from functools import lru_cache
from itertools import combinations_with_replacement

from full import embedding as emb
from full import weak_y as wy
from low import static_norm as st
from low.native_bt import bt_step, parse_bt, show_bt

from . import query_price as qp
from .activate import translate
from .shared_forests import Branch, _embedded, _hot, _key, _need, _one, _rows

Y_TOP = (1, 3, 8, 10)
B_TOP = parse_bt("(0)(1^(2,1),1^(2,1),1)(2^(3,1),2^(3,1),2)(3^(4,1),1)")


@lru_cache(maxsize=128)
def _source(k):
    _need(type(k) is int and k > 0, "共享段需要正整数行数")
    y = wy.step(Y_TOP, k)
    c = wy.encode(y)
    return y, c, ((),) + tuple(wy.extend((), 3 * i, 0) for i in range(k))


def _matrix(k, g):
    _need(g and all(len(c) <= k for c in g), "只收非空的 k 行以内的矩阵")
    _need(all(not h and type(p) is int for c in g for p, h in c), "矩阵槽须为裸槽")
    A = st.rows(g)
    _need(st.check(A) and st.parents(A) == g and st.shortest(A) is None, "需要标准有限行矩阵")
    return A


def from_matrix(k, g):
    """g 是从零数的父槽矩阵，空根 ()，其余各槽 (父号, ())。"""
    _, c, letters = _source(k)
    A = _matrix(k, g)
    G = c[:-1] + tuple(c[-1] + tuple(letters[len(h)] for h in v) for v in A)
    y = wy.decode(G)
    _need(wy.encode(y) == G, "读回行表不一致")
    return y


def to_matrix(y):
    y = tuple(y)
    table = wy.encode(y)
    for k in range((len(y) - 3) // 3, 0, -1):
        seed, c, letters = _source(k)
        if y[:len(seed)] != seed:
            continue
        b = len(c) - 1
        rank = {h: ((),) * i for i, h in enumerate(letters)}
        _need(all(v[:b] == c[-1] for v in table[b:]), "出现不同的共享源")
        _need(all(h in rank for v in table[b:] for h in v[b:]), "出现指定低行以外的地址")
        A = tuple(tuple(rank[h] for h in v[b:]) for v in table[b:])
        g = st.parents(A)
        _need(_matrix(k, g) == A, "后段不是有序的裸槽矩阵")
        return k, g
    raise ValueError("不在多行共享段中")


def _lead(col, x, q):
    """q 后的第 j 个原节点从 q+1+j 起编号。"""
    return tuple(
        (q + 1 + p, _key(x, 3 * i))
        for i, (p, _) in enumerate(col)
        if i + 1 == len(col) or col[i + 1][0] != p
    )


def _amount(g, a, b, x):
    """g[a:b] 是完整的一棵底树或其非空前缀。"""
    weak = a + 1 >= b or len(g[a + 1]) <= 1
    left = a + int(weak)
    out = []
    for i in range(left, b):
        c = g[i]
        out.append(tuple((x + 1 + p - left, ()) for p, _ in c) if c else ((x, ()),))
    return tuple(out)


def _chosen(k, g):
    s = 3 * k
    q = s + 1
    out = list(bt_step(B_TOP, k)[:q])
    active = len(g) > 1 and bool(g[1])
    out.append(_hot(q, s, s) if active else ((s, _key(q, s)), (s, _one(q))))
    a = 0
    for j, c in enumerate(g):
        if not active and j == 0:
            continue
        if not c:
            a = j
        x = len(out)
        col = _lead(c, x, q)
        if j + 1 < len(g) and g[j + 1]:
            col += _hot(x, q, s)
        else:
            col += ((q, _key(x, s)), (q, _amount(g, a, j + 1, x) + _one(x)))
        out.append(col)
    return tuple(out)


def candidate(y):
    k, g = to_matrix(y)
    b = _chosen(k, g)
    _need(emb.bt_standard(b), "上端未通过原生标准性检查")
    return b


def decode_on_image(b):
    for k in range((len(b) - 2) // 3, 0, -1):
        q = 3 * k + 1
        if b[:q] != bt_step(B_TOP, k)[:q]:
            continue
        g = [] if b[q] == _hot(q, q - 1, q - 1) else [()]
        for x in range(q + 1, len(b)):
            col = []
            for p, h in b[x]:
                if p <= q:
                    break
                r = next((r for r in range(k) if h == _key(x, 3 * r)), -1)
                _need(r >= len(col), "附高不能解回低行")
                col.extend([(p - 1 - q, ())] * (r + 1 - len(col)))
            g.append(tuple(col))
        g = tuple(g)
        y = from_matrix(k, g)
        _need(_chosen(k, g) == b, "不在候选像上")
        return y
    raise ValueError("不在候选像上")


def _physical(y, k, g, n):
    width = len(g)
    s = 3 * k
    q = s + 1
    z = wy.step(y, n, check=False)
    _need(len(z) == q + (n + 1) * width, "实际支长有误")
    rows = wy.rows(z, check=False)
    low = tuple(wy.extend((), 3 * r, 0) for r in range(k + 1))
    high = wy.extend((), s, 1)
    extras = ()
    for i in range(n + 1):
        u = q + i * width
        extras += (wy.extend(high, u, 0),)
        for j, c in enumerate(g, 1):
            if i == n and j == width:
                break
            ps = tuple(u + 1 + p for p, _ in c) + (u,) * (k + 1 - len(c))
            expected = tuple(zip(low, ps)) + tuple((h, u) for h in extras)
            expected += ((high, s if j == width else u),)
            _need(tuple(rows[u + j]) == expected, "实际自由行或收费父号与公式不合")
    return z


def _variant(k, g, b, n):
    s = 3 * k
    q = s + 1
    if len(g) == 1:
        return b[:-1] + (((s, _key(q, s)),) + ((s, ()),) * (n + 1),)
    cold = not g[1]
    width = len(b) - q - 1
    a = max(i for i, c in enumerate(g) if not c)
    out = list(b[:-1])
    for i in range(1, n + 1):
        x = q + i * width
        p = x - width
        col = _lead(g[-1], x, p)
        col += ((p, _key(x, s)),) + ((p, _amount(g, a, len(g), x)),) * i
        no_body = width == 2 and not cold and i == n
        col += ((s, _one(x)),) if cold or no_body else ((s, _key(x, s)), (s, ()))
        out.append(col)
        if no_body:
            break
        out.extend(translate(b[q + 1 : -1], q, i * width))
        if i == n and a < len(g) - 1:
            u = x + width - 1
            col = _lead(g[-2], u, x)
            col += ((x, _key(u, s)),) + ((x, _amount(g, a, len(g), u)),) * i
            col += ((x, _amount(g, a, len(g) - 1, u) + _one(u)),)
            out[-1] = col
    return tuple(out)


def branch(y, n):
    _need(type(n) is int and n > 0, "取正整数支号")
    y = tuple(y)
    k, g = to_matrix(y)
    q = 3 * k + 1
    z = _physical(y, k, g, n)
    b = _chosen(k, g)
    _need(emb.bt_standard(b), "未得到标准 BT 上端")
    v = _variant(k, g, b, n)
    lower = bt_step(b, n)
    upper = bt_step(b, n + 1)
    if len(g) == 1:
        _need(v == upper, "单叶末步有误")
    else:
        width = len(b) - q - 1
        x = q + n * width
        cut = v[:x] + (tuple((p, h) for p, h in v[x] if p >= q),)
        raised = lower[:-1] + (lower[-1] + ((q, ()),),)
        _need(raised <= upper and emb.bt_standard(raised), "末裸升阶不合法")
        _embedded(_rows(lower), _rows(cut), lambda i: i if i < q else i + (n - 1) * width)
        _embedded(_rows(v), _rows(bt_step(raised, n)), lambda i: i)
    t = qp.normalize(v, verify=True)
    _need(lower < t <= upper and emb.bt_standard(t), "未通过两侧界")
    return Branch(z, b, v, t)


def matrices(k, nodes):
    """逐一枚举至多 nodes 列、至多 k 行的非空标准有限行矩阵。"""
    def walk(g):
        yield g
        m = len(g)
        if m < nodes:
            for d in range(k + 1):
                for ps in combinations_with_replacement(range(m), d):
                    f = g + (tuple((p, ()) for p in reversed(ps)),)
                    A = st.rows(f)
                    if st.check(A) and st.parents(A) == f and st.shortest(A) is None:
                        yield from walk(f)

    if nodes > 0:
        yield from walk(((),))


def test(k, nodes):
    prev = None
    count = 0
    for g in sorted(matrices(k, nodes)):
        y = from_matrix(k, g)
        b = candidate(y)
        _need((k, g) == to_matrix(y) and y == decode_on_image(b), "两侧直读不互逆")
        if prev:
            _need(prev[0] < y and prev[1] < b, "候选违反严格保序")
        if len(g) == 1:
            _need(y == wy.step(Y_TOP, k) and bt_step(B_TOP, k - 1) < b < bt_step(B_TOP, k),
                  "共尾边界错误")
        if k == 1:
            from . import shared_forests as sf
            _need(b == sf.candidate(y), "单行投影与森林稿不合")
        prev = y, b
        for n in (1, 2, 3):
            result = branch(y, n)
            if k == 1:
                _need(result == sf.branch(y, n), "单行支与森林稿不合")
        count += 1
    print(f"{k} 行以内，至多 {nodes} 列，{count} 个上端和 {3*count} 个正支通过")


if __name__ == "__main__":
    import argparse
    from low import parse_y

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("word", nargs="?")
    parser.add_argument("--rows", type=int, default=2)
    parser.add_argument("--nodes", type=int, default=5)
    parser.add_argument("-n", type=int, default=2)
    args = parser.parse_args()
    if args.word:
        v = parse_y(args.word)
        k, g = to_matrix(v)
        r = branch(v, args.n)
        print("矩阵", k, show_bt(g))
        print("候选上端", show_bt(r.upper))
        print("回读", decode_on_image(r.upper))
        print("实际支", r.source)
        print("支候选", show_bt(r.normal))
    else:
        test(args.rows, args.nodes)
