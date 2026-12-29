"""第二层入口可带一段相对弱树。见 metapair.md。"""
from __future__ import annotations

from functools import lru_cache

from low import bridge as old, plain_y
from low.bridge import _add_group, _label, _closure, _INITIAL, _D
from low.native_bt import bt_step,parse_bt,reachable
from low.static_norm import normalize,rise

from . import weak_y as wy

B0=old.BT_MAX
Y0=old.Y_MAX
BT_TOP=B0+parse_bt("(5^(6,3))(5,3)")
Y_TOP=Y0+(13,19,22,10)

_VIRTUAL=(3,)
_INNER=_INITIAL+(((0,()),(0,())),((2,_VIRTUAL),))
_W=((2,()),(0,()))


def _mark(n):
    return (2,n,0)


def _height_key(h):
    start=()
    if len(h)>=6 and h[5] and h[5][0][0]==4:
        top=h[5][0][1]
        if top and top[0]==2:
            start=top[1]
    if start and h==_INNER+(_W,((4,_mark(start)),)):
        return _mark(start)
    return (2,start,1,h)


def _bt_height(forest, owner, q, skip=0):
    """把高度中的外名、宿主和内列分别放在虚拟根、2 号点和后续点。"""

    def rebase(p):
        if p == q:
            return 0
        if p == owner:
            return 2
        if p < owner:
            raise ValueError("本段不能在一个高度中同时使用两个旧根")
        return p - owner + 3-skip

    def move(f):
        return tuple(tuple((rebase(p), move(h)) for p, h in c) for c in f)

    # 第 1、3 列只在 _bt_key 中用两枚保留号替换。
    wrapped = ((), (), _INNER[2], ()) + move(forest)
    return _height_key(_bt_key(wrapped, 0, True, True))


@lru_cache(maxsize=4096)
def _bt_key(forest, base=0, active=False, inner=False):
    """active 保留当前根的活动高度，inner 另有虚拟的高度前缀。"""
    counts = {}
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
                    if p + 1 != z or len(h) != 1 or len(column) != 1:
                        raise ValueError("本名记号须紧接宿主且独占一列")
                    exponent = _mark(((),))
                    counts[p] = ((),)
                # 第二类入口后面直到离开整棵底树的区间给出本次指数。
                elif active and not next_level and q in counts:
                    if p+1!=z or len(h)!=1 or len(column)!=1 or source!=((q,()),(q,())):
                        raise ValueError("二级记号的入口不完整")
                    begin=j
                    while j<len(forest) and forest[j] and forest[j][0][0]>=p:
                        j+=1
                    if j>begin and forest[begin]==((p,()),(base,())):
                        beta=_bt_height(forest[begin:j],p,base,skip=1)
                    else:
                        weak=tuple(((begin+base-1,()),) if c==((p,()),) else c for c in forest[begin:j])
                        beta=_label(_bt_key(weak,begin+base))
                    counts[q]=rise(counts[q],beta)
                    exponent = _mark(counts[q])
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


def _y_height(supported, ordinary):
    """在带外名的前段后，接回普通内森林。"""
    table = list(_y_key(tuple(supported), True, True))
    start = len(table)
    for c in ordinary:
        if not c:
            table.append(((2, ()),))
        else:
            table.append(tuple((p + start, h) for p, h in c))
    return _height_key(normalize(tuple(table), verify=True))


def _pack_y(g, active=False, inner=False):
    """副列子树按其所在高度独立重基。"""
    counts = {}
    atoms = []
    names = {}
    i = 0
    while i < len(g):
        p, tag = g[i]
        names[i] = len(atoms)
        j = i + 1
        exponent = None
        if inner and i in (2, 4):
            exponent = _D if i == 2 else _VIRTUAL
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
                    if i != anchor + 1:
                        raise ValueError("本标记须紧接两行宿主")
                    exponent = _mark(((),))
                    counts[anchor] = ((),)
                    j += 2
                # 第二类入口后面直到离开整棵底树的区间给出本次指数。
                elif active and not next_level and q in counts:
                    if i!=anchor+1 or g[anchor]!=((q,q),False):
                        raise ValueError("二级记号的入口不完整")
                    j += 2
                    begin=j
                    while j<len(g) and g[j][0] and g[j][0][0]>=anchor:
                        j+=1
                    if j>begin and g[begin]==((anchor,1),False):
                        weak=[((),False),((0,),False),((1,1),False),((1,1),False),((3,3,3),False)]
                        def move(p):
                            if p==anchor:return 3
                            if p==1:return 1
                            if p<begin:raise ValueError("相对弱树有其它旧名")
                            return p-begin+5
                        for ps,high in g[begin:j]:weak.append((tuple(move(p)for p in ps),high))
                        beta=_height_key(_y_key(tuple(weak),True,True))
                    else:
                        weak=[((),False)]
                        for ps,high in g[begin:j]:
                            if ps==(anchor,):weak.append(((0,),False))
                            else:
                                if any(p<begin for p in ps):raise ValueError("一行材料跨过挂接点")
                                weak.append((tuple(1+p-begin for p in ps),high))
                        beta=_label(_y_key(tuple(weak),False,False,True))
                    counts[q]=rise(counts[q],beta)
                    exponent = _mark(counts[q])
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
def _y_key(g, active=False, inner=False,detach=False):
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

    if active or detach:
        # 上一步保留的虚拟根只服务于读行名，静态表内不再保留。
        out = [
            () if c == ((0, ()),) else tuple((p - 1, h) for p, h in c) for c in out[1:]
        ]
    return normalize(tuple(out), verify=True)



@lru_cache(maxsize=4096)
def y_key(y):
    return _y_key(old.plain_y.encode(y))


def to_BT(y, *, check=True, fast=True):
    y = tuple(y)
    if y <= Y0:
        return old.to_BT(y, check=check)
    if y > Y_TOP or check and not wy.standard(y):
        raise ValueError("需要闭段以内的标准 Y 词")
    if y == Y_TOP:
        return BT_TOP
    key = y_key(y)
    if fast:
        from experimental.ladder import predict
        try:
            b = predict(y, check=True)
            if B0 < b < BT_TOP and _bt_key(b) == key:
                return b
        except (ArithmeticError, ValueError, AssertionError, KeyError, IndexError, RecursionError):
            pass
    return old._locate(BT_TOP, key, bt_step, _bt_key)


def from_BT(b, *, check=True):
    if b <= B0:
        return old.from_BT(b, check=check)
    if b > BT_TOP or check and not reachable(BT_TOP, b):
        raise ValueError("需要闭段以内的标准 BT 项")
    if b == BT_TOP:
        return Y_TOP
    return old._locate(Y_TOP, _bt_key(b), lambda w, n: wy.step(w, n, check=False), y_key)


def replay(count=80):
    """从两棵真树分别取前驱，再核对无候选捷径的往返。"""
    from random import Random

    from full.embedding import bt_standard
    from low.native_bt import _prefix, _word

    if not wy.standard(Y_TOP) or not bt_standard(BT_TOP):
        raise AssertionError("端点不标准")
    for n in range(7):
        a = _bt_key(bt_step(BT_TOP, n))
        b = y_key(wy.step(Y_TOP, n))
        c = _bt_key(bt_step(BT_TOP, n + 1))
        if not a == b < c:
            raise AssertionError(("对应", n))
    random = Random(912244)
    pairs = set()
    for j in range(count):
        if j % 2:
            y = Y_TOP
            for _ in range(random.randrange(1, 6)):
                y = wy.step(y, random.choice((0, 1, 1, 2)), check=False)
                if len(y) > 32:
                    y = y[:random.randrange(15, 31)]
                if y <= Y0:
                    break
            if y <= Y0:
                continue
            b = to_BT(y, fast=False)
            if from_BT(b) != y:
                raise AssertionError(("Y", y, b))
        else:
            b = BT_TOP
            for _ in range(random.randrange(1, 6)):
                b = bt_step(b, random.choice((0, 1, 1, 2, 3)))
                if sum(1 for _ in _word(b)) > 46:
                    b = _prefix(b, random.randrange(15, 42))
                if b <= B0:
                    break
            if b <= B0:
                continue
            y = from_BT(b)
            if to_BT(y, fast=False) != b:
                raise AssertionError(("BT", b, y))
        pairs.add((b, y))
    ordered = sorted(pairs)
    if any(u[1] >= v[1] for u, v in zip(ordered, ordered[1:])):
        raise AssertionError("顺序不一致")
    print(f"前七支逐支对应通过，另核对了 {len(pairs)} 个不同的点的两向定位及次序")


if __name__ == "__main__":
    replay()
