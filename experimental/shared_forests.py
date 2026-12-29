"""一组共享上父的候选读法及局部夹逼，见 shared_forests.md。

只保证所选子族到其像的字面双向计算。整段上的等秩性仍待证明。
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from full import embedding as emb
from full import weak_y as wy
from low.native_bt import bt_step, show_bt

from . import dynamic_norm as d
from . import open_price as op
from . import query_price as qp
from .activate import translate

ROOT = 3
PARENT = 4
BASE = (1, 3, 8, 9, 12)


def _need(value, msg):
    if not value:
        raise ValueError(msg)


def _one(x):
    return (((x, ()),),)


def _key(x, s=ROOT):
    return (((x, ()), (s, ())),)


def _hot(x, q, s=ROOT):
    return ((q, _key(x, s)), (q, _key(x, s)), (q, ()))


def _lead(x, p, q):
    return () if p == q else ((p, _key(x, 0)),)


def _parents(y):
    _need(len(y) > 5 and y[:5] == BASE, "需要前缀 1,3,8,9,12 和非空共享段")
    stack = []
    out = []
    for i, value in enumerate(y[5:], 5):
        dep, rem = divmod(value - 12, 8)
        _need(not rem and 1 <= dep <= len(stack) + 1, "共享段的层数不合格")
        del stack[dep - 1 :]
        out.append(stack[-1] if stack else PARENT)
        stack.append(i)
    _need(wy.standard(y), "需要标准弱 ω-Y 词")
    return tuple(out)


def _child(ps, root, end, host):
    """root 以后的子森林改为闭高度。"""
    return tuple(
        ((host if p == root else host + p - root, ()),)
        for p in ps[root + 1 - 5 : end + 1 - 5]
    )


def _forest(ps):
    q = PARENT
    common = [(), _hot(1, 0, 0), _hot(2, 1, 0), ((2, _key(3, 0)),)]
    first_hot = len(ps) > 1 and ps[1] > q
    common.append(_hot(4, 3) if first_hot else ((3, _key(4)), (3, _one(4))))
    root = 5
    for j, p in enumerate(ps):
        if not first_hot and not j:
            continue
        i = j + 5
        x = len(common)
        if p == q:
            root = i
        inner = _lead(x, p, q)
        if j + 1 < len(ps) and ps[j + 1] > q:
            inner += _hot(x, q)
        else:
            inner += ((q, _key(x)), (q, _child(ps, root, i, x) + _one(x)))
        common.append(inner)
    return tuple(common)


def candidate(y):
    """由共享段给出候选标准 BT。"""
    out = _forest(_parents(tuple(y)))
    _need(emb.bt_standard(out), "候选未通过原生标准性检查")
    return out


def decode_on_image(b):
    """只对这组候选像反读；不在像上时抛出 ValueError。"""
    _need(len(b) >= 5, "不在共享段候选像中")
    y = list(BASE)
    if b[4] == ((ROOT, _key(4)), (ROOT, _one(4))):
        y.append(20)
    for col in b[5:]:
        _need(bool(col) and PARENT <= col[0][0] < len(y), "不能反读非共享的首父")
        y.append(y[col[0][0]] + 8)
    _need(candidate(y) == b, "不在共享段候选像中")
    return tuple(y)


def _physical(y, ps, n):
    """从原生支重新读出所有行，核对几何等式。"""
    q = PARENT
    width = len(ps)
    a = wy.extend((), 0, 0)
    l = wy.extend((), ROOT, 0)
    m = wy.extend((), ROOT, 1)
    word = wy.step(y, n, check=False)
    _need(len(word) == q + 1 + (n + 1) * width - 1, "实际份数长度错误")
    cols = wy.rows(word, check=False)
    extra = ()
    for i in range(n + 1):
        v = q + i * width
        extra += (wy.extend(m, v, 0),)
        for offset, p in enumerate(ps, 1):
            if i == n and offset == width:
                break
            expected = ((a, p + i * width), (l, v)) + tuple((h, v) for h in extra)
            expected += ((m, ROOT if offset == width else v),)
            _need(tuple(cols[v + offset]) == expected, "复制后的行名或实际父号不同")
    return word


def _variant(ps, B, n):
    """生成下支在候选读法中的未规范表。"""
    q = PARENT
    cold_first = len(ps) == 1 or ps[1] == q
    if len(ps) == 1:
        return B[:-1] + (((ROOT, _key(q)),) + ((ROOT, ()),) * (n + 1),)
    L = len(B) - q - 1
    src = len(ps) + q
    last = max(i for i, p in enumerate(ps, 5) if p == q)
    V = list(B[:-1])
    for i in range(1, n + 1):
        x = q + i * L
        p = x - L
        C = _lead(x, ps[-1] + (i - 1) * L, p)
        C += ((p, _key(x)),) + ((p, _child(ps, last, src, x)),) * i
        no_body = L == 2 and not cold_first and i == n
        if cold_first or no_body:
            C += ((ROOT, _one(x)),)
        else:
            C += ((ROOT, _key(x)), (ROOT, ()))
        V.append(C)
        if no_body:
            break
        V.extend(translate(B[q + 1 : -1], q, i * L))
        if i == n and last < src:
            u = x + L - 1
            C = _lead(u, ps[-2] + i * L, x)
            C += ((x, _key(u)),) + ((x, _child(ps, last, src, u)),) * i
            C += ((x, _child(ps, last, src - 1, u) + _one(u)),)
            V[-1] = C
    return tuple(V)


def _rows(forest):
    columns = op.encode(forest)
    A = d.rows(columns)
    _need(qp.eligible(A) and d.parents(A) == columns, "水平语法检验失败")
    return A


def _embedded(A, Z, f):
    for j, c in enumerate(A):
        _need(f(j) < len(Z), "嵌入超出目标末列")
        for i, v in enumerate(c):
            # 此处所有开放名字都是 0 或 3，嵌入不移动两者。
            _need(v <= Z[f(j)][f(i)], "有一层祖先要求未被覆盖")


@dataclass(frozen=True)
class Branch:
    source: tuple
    upper: tuple
    raw: tuple
    normal: tuple


def branch(y, n):
    """检查给定 n≥1 上的下支候选及两边界。"""
    _need(type(n) is int and n >= 1, "应取正的整份数")
    y = tuple(y)
    ps = _parents(y)
    z = _physical(y, ps, n)
    B = _forest(ps)
    _need(emb.bt_standard(B), "上端未通过原生标准性检查")
    V = _variant(ps, B, n)
    lower = bt_step(B, n)
    upper = bt_step(B, n + 1)
    if len(ps) == 1:
        _need(V == upper, "单叶的裸尾数有误")
    else:
        q = PARENT
        L = len(B) - 1 - q
        point = q + n * L
        cut = V[:point] + (tuple((p, h) for p, h in V[point] if p >= q),)
        raised = lower[:-1] + (lower[-1] + ((q, ()),),)
        _need(raised <= upper and emb.bt_standard(raised), "不合格的升一上界")
        _embedded(_rows(lower), _rows(cut), lambda i: i if i < q else i + (n - 1) * L)
        _embedded(_rows(V), _rows(bt_step(raised, n)), lambda i: i)
    C = qp.normalize(V, verify=True)
    _need(lower < C <= upper and emb.bt_standard(C), "首个覆盖支不在 n+1")
    return Branch(z, B, V, C)


def sample(max_nodes=9):
    """枚举所有不超过给定节点数的标准形状。"""

    def words(y):
        yield y
        if len(y) >= len(BASE) + max_nodes:
            return
        for digit in range(20, y[-1] + 9, 8):
            z = y + (digit,)
            if wy.standard(z):
                yield from words(z)

    stats = Counter()
    prior = None
    for w in words(BASE + (20,)):
        b = candidate(w)
        _need(decode_on_image(b) == w, "双向回读不一致")
        if prior is not None:
            _need(prior < b, "候选没有严格递增")
        prior = b
        stats["words"] += 1
        for n in (1, 2, 3):
            branch(w, n)
            stats["branches"] += 1
    return stats


if __name__ == "__main__":
    import argparse

    from low import parse_y

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("word", nargs="?", help="用逗号分隔的词；省略时运行枚举")
    parser.add_argument("-n", type=int, default=2, help="欲核对的完整份数")
    parser.add_argument("--nodes", type=int, default=9)
    args = parser.parse_args()
    if args.word:
        given = parse_y(args.word)
        result = branch(given, args.n)
        print("上端候选", show_bt(result.upper))
        print("候选像上反读", decode_on_image(result.upper))
        print("原生下支", result.source)
        print("下支候选", show_bt(result.normal))
        print("下支候选的第一覆盖下标", args.n + 1)
    else:
        print(dict(sample(args.nodes)))
