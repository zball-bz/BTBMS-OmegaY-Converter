"""BTBMS 与无提取弱 ω-Y 的闭初段互译。

输入默认检查标准性。外部父列格式从 1 起，Python 森林元组从 0 起。
本文件只声明已给出纸面推导的初段，不包含高端试验性规则。
"""

from __future__ import annotations

import argparse
import json
from functools import lru_cache

if __package__:
    from . import native_bt, plain_y
    from .native_bt import bt_step, parse_bt, show_bt
    from .plain_y import parse_y, show_y
    from .static_norm import normalize
else:
    import native_bt
    import plain_y
    from native_bt import bt_step, parse_bt, show_bt
    from plain_y import parse_y, show_y
    from static_norm import normalize

y_step = plain_y.y_step

Y_OMEGA = (1, 3, 4, 2, 5, 8, 10)
BT_OMEGA = parse_bt("(0)(1^(2,1))")
Y_V = Y_OMEGA + (4, 9, 14, 16)
BT_C = parse_bt("(0)(1^(2,1))(1,1)(3^(4,1))")
Y_Z = Y_V[:-1] + (17,)
BT_D = parse_bt("(0)(1^(2,1))(1,1)(3^(4,3))")
Y_MAX = Y_Z + (7,)
BT_MAX = BT_D + parse_bt("(3,3)")


# 高度域用 (2, 高度的局部标准表)。两枚保留号高于所有实际高度。
_D = (4,)
_G = (3,)
_INITIAL = ((), ((0, _D),))
_INNER = _INITIAL + (((0, ()), (0, ())), ((2, _G),))


def _closure(index):
    """实际闭包点以已经标准化的完整局部表为下标。"""
    if index[:2] != _INITIAL:
        raise ValueError("局部标准表缺少首记号")
    return (1, index, 0)


def _label(table):
    """按第一幂的闭包点与表的延长比较。J_c 与 c 合并为单一编码。"""
    if not table:
        return ()
    lead = table[1][0][1] if len(table) > 1 and table[1] else ()
    index = lead[1] if lead else ()
    if index and table == ((), ((0, _closure(index)),)):
        return _closure(index)
    return (1, index, 1, table)


def _bt_height(forest, owner, q):
    """把高度中的外名、宿主和内列分别放在虚拟根、2 号点和后续点。"""

    def rebase(p):
        if p == q:
            return 0
        if p == owner:
            return 2
        if p < owner:
            raise ValueError("本段不能在一个高度中同时使用两个旧根")
        return p - owner + 3

    def move(f):
        return tuple(tuple((rebase(p), move(h)) for p, h in c) for c in f)

    # 第 1、3 列只在 _bt_key 中用两枚保留号替换。
    wrapped = ((), (), _INNER[2], ()) + move(forest)
    return (2, _bt_key(wrapped, 0, True, True))


@lru_cache(maxsize=4096)
def _bt_key(forest, base=0, active=False, inner=False):
    """active 保留当前根的活动高度，inner 另有虚拟的高度前缀。"""
    out = []
    positions = {}
    i = 0
    while i < len(forest):
        z = i + base
        column = forest[i]
        positions[z] = len(out)
        j = i + 1
        if inner and i in (1, 3):
            out.append(_INNER[i])
            i = j
            continue
        if base and not active and column == ((base - 1, ()),):
            out.append(())
            i = j
            continue

        row = []
        for p, h in column:
            if p < base:
                raise ValueError("本层有无法解析的外引用")
            if h and len(h[0]) == 2 and h[0][0] == (z, ()) and not h[0][1][1]:
                q = h[0][1][0]
                if not base <= q <= p:
                    raise ValueError("外名不在本层可用的根上")
                source = forest[p - base]
                next_level = (
                    q == p and len(source) == 2 and all(not ht for _, ht in source)
                )
                if next_level:
                    q = source[1][0]
                if next_level and active and q == base:
                    if inner or p + 1 != z or len(h) != 1 or len(column) != 1:
                        raise ValueError("有限高度上界处的记号应在外表中紧接宿主")
                    exponent = _G
                elif active and q == base:
                    if q == p:
                        if len(h) != 1 or len(column) != 1:
                            raise ValueError("本层的首枚孤立记号不完整")
                        exponent = _D
                    else:
                        exponent = _bt_height(h, z, q)
                elif q == p:
                    exponent = _closure(_INITIAL)
                else:
                    if row or z != p + 1 or forest[p - base] != ((q, ()), (q, ())):
                        raise ValueError("外部完整段必须从双裸列开始")
                    while j < len(forest) and forest[j] and forest[j][0][0] >= p:
                        j += 1
                    # 取从同一 q 开始到本段为止的整个局部前缀。
                    relative = ((),) + forest[q - base + 1 : j]
                    row.append((positions[p], _closure(_bt_key(relative, q, True))))
                    break
            else:
                exponent = _label(_bt_key(h, z + 1))
            row.append((positions[p], exponent))
        out.append(tuple(row))
        i = j
    return normalize(tuple(out), verify=True)


def _relative_y(g, q, end):
    """重基时保留一列虚拟根，记录 q 的第一行。"""
    part = [((), False), ((0,), False)]
    for parents, high in g[q + 1 : end]:
        if not parents or any(a < q for a in parents):
            raise ValueError("外名表中有无法重基的早父")
        part.append((tuple(a - q + 1 for a in parents), high))
    return _y_key(tuple(part), True)


def _add_group(target, g, j, q):
    """带活跃旧名的副列占一根。首个付款点只有在有后裔时才再占一列。"""
    first = j
    names = {first: len(target), q: 1}
    target.append(((3, 1), False))
    j += 1
    if j + 1 == len(g) or not g[j + 1][0] or g[j + 1][0][0] < j:
        j += 1
    while j < len(g) and g[j][0] and g[j][0][0] >= first:
        parents, tag = g[j]
        names[j] = len(target)
        target.append((tuple(names[a] for a in parents), tag))
        j += 1
    return j


def _y_height(supported, ordinary):
    """在带外名的前段后，接回普通内森林。"""
    table = list(_y_key(tuple(supported), True, True))
    start = len(table)
    for c in ordinary:
        if not c:
            table.append(((2, ()),))
        else:
            table.append(tuple((p + start, h) for p, h in c))
    return (2, normalize(tuple(table), verify=True))


def _pack_y(g, active=False, inner=False):
    """副列子树按其所在高度独立重基。"""
    atoms = []
    names = {}
    i = 0
    while i < len(g):
        p, tag = g[i]
        names[i] = len(atoms)
        j = i + 1
        exponent = None
        if inner and i in (2, 4):
            exponent = _D if i == 2 else _G
        elif tag:
            anchor = p[0]
            if any(a != anchor for a in p):
                raise ValueError("无所属主列的副列")

            def paired(k):
                return (
                    k + 1 < len(g)
                    and len(p) >= 2
                    and g[k] == ((i,) + p[1:], True)
                    and not g[k + 1][1]
                    and len(g[k + 1][0]) == 2
                    and g[k + 1][0][0] == k
                )

            supported = None
            if paired(j):
                q = g[j + 1][0][1]
                next_level = q == anchor and len(g[anchor][0]) == 2
                if next_level:
                    q = g[anchor][0][1]
                if next_level and active and q == 1:
                    if inner or i != anchor + 1:
                        raise ValueError("本标记须紧接两行宿主")
                    exponent = _G
                    j += 2
                elif active and q == 1:
                    if q == anchor:
                        exponent = _D
                        j += 2
                    else:
                        supported = [
                            ((), False),
                            ((0,), False),
                            ((1, 1), False),
                            ((1, 1), False),
                            ((3, 3, 3), False),
                        ]
                        while paired(j) and g[j + 1][0][1] == q:
                            j = _add_group(supported, g, j, q)
                elif q == anchor:
                    exponent = _closure(_INITIAL)
                    j += 2
                else:
                    if g[anchor] != ((q, q), False):
                        raise ValueError("带外名的副列和最初的段首不匹配")
                    j += 2
                    while j < len(g) and g[j][0] and g[j][0][0] >= anchor:
                        j += 1
                    exponent = _closure(_relative_y(g, q, j))
            if exponent is None:
                private = []
                while (
                    j < len(g) and g[j][1] and g[j][0][0] == i and g[j][0][-1] == anchor
                ):
                    k = j + 1
                    while k < len(g) and g[k][0] and g[k][0][0] >= j:
                        k += 1
                    delta = len(private) - j
                    private.append(((), False))
                    for t, high in g[j + 1 : k]:
                        if any(a < j for a in t):
                            raise ValueError("副列的子树越出本段")
                        private.append((tuple(a + delta for a in t), high))
                    j = k
                if supported is None and not any(t for t, _ in private):
                    private.append(((), False))
                ordinary = _y_key(tuple(private))
                exponent = (
                    _y_height(supported, ordinary)
                    if supported is not None
                    else _label(ordinary)
                )
        atoms.append((tuple(names[a] for a in p), exponent))
        i = j
    return tuple(atoms)


@lru_cache(maxsize=2048)
def _y_key(g, active=False, inner=False):
    atoms = _pack_y(g, active, inner)
    roots = plain_y.row_roots(atoms)
    count = len(atoms)
    # end[i] 为底树子树右端，第一个不再经过 i 的列。
    end = [i + 1 for i in range(count)]
    for j in reversed(range(count)):
        p, _ = atoms[j]
        if p:
            end[p[0]] = max(end[p[0]], end[j])
    heads = {}
    omitted = set()
    names = {}
    out = []
    for j, (p, h) in enumerate(atoms):
        if h is not None:
            heads[p[0]] = j
        if j in omitted:
            continue
        names[j] = len(out)
        col = []
        for r, (u, q) in enumerate(zip(p, roots[j])):
            a = heads.get(q)
            e = ()
            if a is not None and j < end[a]:
                if r + 1 < len(p) or h is not None or j + 1 < end[a]:
                    e = atoms[a][1]
                elif (
                    j + 1 < count
                    and atoms[j + 1][1] is not None
                    and atoms[j + 1][0][0] == q
                ):
                    # 跨入下一主分支时，用下一主列的宽度。
                    e = atoms[j + 1][1]
                    if end[j + 1] == j + 2:
                        omitted.add(j + 1)
            parent = names[u]
            while col and col[-1][0] == parent and col[-1][1] < e:
                col.pop()
            col.append((parent, e))
        out.append(tuple(col))

    if active:
        # 上一步保留的虚拟根只服务于读行名，静态表内不再保留。
        out = [
            () if c == ((0, ()),) else tuple((p - 1, h) for p, h in c) for c in out[1:]
        ]
    return normalize(tuple(out), verify=True)


def _locate(top, key, step, read):
    """选首个覆盖目标的原生支，直到两者静态标准表相等。"""
    while True:

        def image(n):
            t = step(top, n)
            return read(t), t

        hi = 0
        value, z = image(hi)
        if value < key:
            lo = 0
            hi = 1
            while True:
                previous = z
                value, z = image(hi)
                if value >= key:
                    break
                if previous == z:
                    raise ValueError("没有覆盖目标的支，请核对标准性")
                lo = hi
                hi *= 2
            while hi - lo > 1:
                mid = (hi + lo) // 2
                v, t = image(mid)
                if v < key:
                    lo = mid
                else:
                    value, z, hi = v, t, mid
        if value == key:
            return z
        if z == top:
            raise ValueError("未找到目标")
        top = z


def is_standard_y(y):
    return plain_y.reachable(Y_MAX, tuple(y))


def is_standard_bt(t):
    return native_bt.reachable(BT_MAX, t)


def _install_closed(table, base=0):
    """严格低于第一个常量时，可直接装回闭高度，省去反查。"""
    out = []
    for j, col in enumerate(table, base):
        if not col and base:
            out.append(((base - 1, ()),))
        else:
            out.append(
                tuple(
                    (p + base, _install_closed(h[3], j + 1) if h else ())
                    for p, h in col
                )
            )
    return tuple(out)


def to_BT(y, *, check=True):
    y = tuple(y)
    if any(type(n) is not int or n < 1 for n in y) or (y and y[0] != 1):
        raise ValueError("非空 ω-Y 应以 1 开始，所有项均为正整数")
    if y > Y_MAX:
        raise ValueError("超出本程序已处理的 ω-Y 闭区间")
    if check and not is_standard_y(y):
        raise ValueError("输入不是该初段中的 ω-Y 标准项")
    if y == Y_MAX:
        return BT_MAX
    if y == Y_OMEGA:
        return BT_OMEGA
    score = _y_key(plain_y.encode(y))
    if y < Y_OMEGA:
        return _install_closed(score)
    return _locate(BT_MAX, score, bt_step, _bt_key)


def from_BT(t, *, check=True):
    if t > BT_MAX:
        raise ValueError("超出本程序已处理的 BT 闭区间")
    if check and not is_standard_bt(t):
        raise ValueError("输入不是该初段中的 BT 标准项")
    if t == BT_MAX:
        return Y_MAX
    if t == BT_OMEGA:
        return Y_OMEGA
    top = Y_MAX if t > BT_OMEGA else Y_OMEGA
    g = _locate(plain_y.encode(top), _bt_key(t), plain_y.step_profile, _y_key)
    return plain_y.decode(g)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("system", choices=["y", "bt"], help="输入记号")
    cli.add_argument("term", help="数列或一基 BT 父列式，空式用 ∅")
    cli.add_argument("--roundtrip", action="store_true", help="反向复算")
    cli.add_argument("--json", action="store_true", help="输出 JSON")
    args = cli.parse_args()
    try:
        if args.system == "y":
            y = parse_y(args.term)
            b = to_BT(y)
            result = show_bt(b)
            ok = not args.roundtrip or from_BT(b) == y
        else:
            b = parse_bt(args.term)
            y = from_BT(b)
            result = show_y(y)
            ok = not args.roundtrip or to_BT(y) == b
    except ValueError as err:
        cli.error(str(err))
    if not ok:
        raise RuntimeError("复算不一致")
    if args.json:
        data = {"y": show_y(y), "bt": show_bt(b)}
        if args.roundtrip:
            data["roundtrip"] = True
        print(json.dumps(data, ensure_ascii=False))
    else:
        print(result)
        if args.roundtrip:
            print("往返一致")


if __name__ == "__main__":
    main()
