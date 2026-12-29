"""单根 BT 的弱区替换与有限支撑字母表，见 template_weak.md。"""
from __future__ import annotations
from dataclasses import dataclass

from low.native_bt import _copy, parse_bt, show_bt, bt_step
from full.embedding import LIMIT, bt_standard


@dataclass(frozen=True)
class Weak:
    parent: int
    name: object


def code(f, stack=(), n=0):
    """真标准单根表的弱区编码。父号改为只数保留列的位置。"""
    i = 0
    out = []
    while i < len(f):
        c = f[i]
        if len(c) == 1 and not c[0][1]:
            p = c[0][0]
            j = i+1
            while j < len(f) and f[j] and f[j][0][0] >= p:
                j += 1
            w = tuple(() if a == c else _copy((a,), 0, -len(stack))[0]
                      for a in f[i:j])
            out.append(Weak(stack[p], w))
            stack += (None,)*(j-i)
            i = j
        else:
            out.append(tuple((stack[p], code(h, stack+(n,), n+1)) for p, h in c))
            stack += (n,)
            n += 1
            i += 1
    return tuple(out)


def build(g, rename=None, stack=(), n=0):
    """依次安装各弱区。默认各名字即相应的非空 BT 标准表。"""
    out = []
    for item in g:
        if isinstance(item, Weak):
            w = item.name if rename is None else rename[item.name]
            if not w:
                raise ValueError("非空弱区不能换成空表")
            p = stack[item.parent]
            out.extend(((p, ()),) if not a else _copy((a,), 0, n)[0] for a in w)
            n += len(w)
        else:
            out.append(tuple((stack[p], build(h, rename, stack+(n,), n+1))
                             for p, h in item))
            stack += (n,)
            n += 1
    return tuple(out)


def names(g):
    """按读序列出名字。"""
    for item in g:
        if isinstance(item, Weak):
            yield item.name
        else:
            for _, h in item:
                yield from names(h)


def relabel(g, mapping):
    """只改抽象名字，无须展开。"""
    def change(item):
        if isinstance(item, Weak):
            return Weak(item.parent, mapping[item.name])
        return tuple((p, relabel(h, mapping)) for p, h in item)
    return tuple(map(change, g))


def finite_labels(*words):
    """所有输入共用同一个有限线序，名称须可哈希并可排序。"""
    vs = sorted({v for g in words for v in names(g)})
    return {v: ((),)*(i+1) for i, v in enumerate(vs)}


def compare(g, h):
    s = finite_labels(g, h)
    x, y = build(g, s), build(h, s)
    return int(x > y) - int(x < y)


def admissible(g):
    """对抽象单根码，仅在压缩后的有限串上作一次标准性检查。"""
    s = finite_labels(g)
    t = build(g, s)
    return bool(t and not t[0] and all(t[1:]) and bt_standard(t)
                and code(t) == relabel(g, s))


def realize(g, mapping=None, *, check=True):
    """实际装回，失败时报告违反的条件。check=False 须先知码及字母本身合格。"""
    labels = sorted(set(names(g)))
    vs = labels if mapping is None else [mapping[v] for v in labels]
    if any(x >= y for x, y in zip(vs, vs[1:])) or any(not x for x in vs):
        raise ValueError("弱区名字必须严格保序，且非空")
    if check and (not admissible(g) or not all(map(bt_standard, vs))):
        raise ValueError("抽象码或某个字母不标准")
    t = build(g, mapping)
    if t >= LIMIT or (vs and vs[-1] >= t):
        raise ValueError("装回后未严格覆盖支撑，或达到总上界")
    return t


def root_letter(g):
    """抽象强根块是否可在某一充分大的真起点后安装。码首仍含空根。"""
    if len(g) < 2 or g[0] or isinstance(g[1], Weak):
        return False
    s = finite_labels(g)
    t = build(g, s)
    try:
        if __package__:
            from .template_support import analyze
        else:
            from template_support import analyze
        analyze(t[1:])
        return code(t) == relabel(g, s)
    except ValueError:
        return False


def strong_letter(d):
    """从已知可用的强根块提取字母。"""
    if not d or not d[0] or (len(d[0]) == 1 and not d[0][0][1]):
        raise ValueError("块首不是强列")
    return code(((),) + d)


def anchor(g, mapping=None, *, check=True):
    """为实际强根块找充分高的无弱区起点。返回起点和接入后的实例。"""
    if __package__:
        from .template_support import analyze, place
    else:
        from template_support import analyze, place
    labels = sorted(set(names(g)))
    vs = labels if mapping is None else [mapping[v] for v in labels]
    if any(x >= y for x, y in zip(vs, vs[1:])) or any(not x for x in vs):
        raise ValueError("名字替换须严格保序且非空")
    if check and (not root_letter(g) or not all(map(bt_standard, vs))):
        raise ValueError("强根块或名字不合格")
    small = build(g, finite_labels(g))[1:]
    bound = max([analyze(small).witness] + vs)
    n = 0
    while True:
        a = bt_step(LIMIT, n)
        if a > bound:
            return a, place(a, build(g, mapping)[1:])
        n += 1


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bt", help="单根 BT 表，普通一基印法")
    args = parser.parse_args()
    t = parse_bt(args.bt)
    if not t or t[0] or not all(t[1:]) or not bt_standard(t):
        parser.error("输入须为单根真标准表")
    g = code(t)
    for v, label in finite_labels(g).items():
        print("弱区", len(label), show_bt(v))
    print("有限码", show_bt(build(g, finite_labels(g))))
    print("装回", show_bt(realize(g)))
