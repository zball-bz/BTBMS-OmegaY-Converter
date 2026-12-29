"""弱 ω-Y 相对强词的整片弱区、有限实现及实际装回。见 template_y_weak.md。"""
from __future__ import annotations

from dataclasses import dataclass
from full import strong as st, graft_y as gy, ordinal_y as oy, weak_y as wy


@dataclass(frozen=True)
class Weak:
    owner: int
    name: object


def names(g):
    """按读序返回每次实际用到的名字。"""
    for a in g:
        if isinstance(a, Weak):
            yield a.name


def relabel(g, mapping):
    return tuple(Weak(a.owner, mapping[a.name]) if isinstance(a, Weak) else a for a in g)


def thin_code(t, *, check=True):
    """名字直接保留相对薄词 P(V)，不需要拿去做普通正规化。"""
    t = tuple(t)
    if not st.legal(t) or (check and not st.standard(t)):
        raise ValueError("输入须为相对标准强词")
    out = list(st.BASE)
    stack = [2]
    i = 2
    while i < len(t):
        while stack[-1] >= t[i]:
            stack.pop()
        m = stack[-1]
        if t[i] == m+1:
            j = i+1
            while j < len(t) and t[j] > m:
                j += 1
            z = (1,) + tuple(x-m+1 for x in t[i:j])
            out.append(Weak(m, z))
            i = j
        else:
            out.append(t[i])
            stack.append(t[i])
            i += 1
    return tuple(out)


def code(t, *, check=True):
    """实际名字是标准词 V，表示弱区的普通 ω 对数。"""
    g = thin_code(t, check=check)
    return relabel(g, {z: oy.log_omega(z) for z in set(names(g))})


def thin_build(g, mapping=None):
    """各名字已是薄词，或由 mapping 给出对应的薄词。"""
    w = []
    for a in g:
        if isinstance(a, Weak):
            z = a.name if mapping is None else mapping[a.name]
            if len(z) < 2:
                raise ValueError("非空弱区不能置空")
            w.extend(a.owner-1+x for x in z[1:])
        else:
            w.append(a)
    return tuple(w)


def _thin_labels(g, mapping=None, check=False):
    labels = sorted(set(names(g)))
    v = labels if mapping is None else [mapping[x] for x in labels]
    if any(not t for t in v) or any(x >= y for x, y in zip(v, v[1:])):
        raise ValueError("替换须严格保序，且各字母非空")
    if check and not all(map(wy.standard, v)):
        raise ValueError("实际字母须为普通标准词")
    return {x: gy.thin_power(y) for x, y in zip(labels, v)}


def build(g, mapping=None):
    """从普通 ω 对数重装。仅作字面构造。"""
    return thin_build(g, _thin_labels(g, mapping))


def finite_labels(*words):
    """用若干个 1 表示各个正的有限序数。"""
    labels = sorted({x for w in words for x in names(w)})
    return {x: (1,)*(j+1) for j, x in enumerate(labels)}


def finite_thin_labels(*words):
    return {x: (1,) + (2,)*len(t) for x, t in finite_labels(*words).items()}


def admissible(g):
    """不依赖名字的实际值。抽取一次确认切口是约定的最大弱区。"""
    u = finite_thin_labels(g)
    w = thin_build(g, u)
    return st.standard(w) and thin_code(w, check=False) == relabel(g, u)


def compare(g, h):
    u = finite_thin_labels(g, h)
    x, y = thin_build(g, u), thin_build(h, u)
    return int(x > y) - int(x < y)


def thin_allows(g, mapping=None, *, check=True):
    """按相对薄词名称检验，不先将整个候选做普通正规化。"""
    labels = sorted(set(names(g)))
    z = labels if mapping is None else [mapping[x] for x in labels]
    if check and (not admissible(g)
                  or any(len(t)<2 or not gy.thin_standard(t) for t in z)
                  or any(x>=y for x,y in zip(z,z[1:]))):
        return False
    t = thin_build(g, mapping)
    return not z or z[-1] < t


def realize(g, mapping=None, *, check=True):
    """装回普通名字。check=False 须预知有限实现和各个名字合格。"""
    if check and not admissible(g):
        raise ValueError("有限实现或弱区切口不合格")
    labels = _thin_labels(g, mapping, check=check)
    t = thin_build(g, labels)
    if labels and max(labels.values()) >= t:
        raise ValueError("实际强词未按字面严格覆盖各薄词")
    return t


def verify(t):
    """从原始强词切区，以有限实现和严格支撑作独立判断。"""
    if not st.legal(t):
        return False
    return thin_allows(thin_code(t, check=False))


if __name__ == "__main__":
    from argparse import ArgumentParser
    p = ArgumentParser(description=__doc__)
    p.add_argument("word", help="相对强词，以逗号分隔")
    args = p.parse_args()
    t = tuple(map(int, args.word.split(",")))
    g = thin_code(t, check=False)
    for v in sorted(set(names(g))):
        if not gy.thin_standard(v):
            p.error("某片弱区不满足内部相对返回")
        print("薄词", v, "对数", oy.log_omega(v))
    print("有限实现", thin_build(g, finite_thin_labels(g)))
    print("判定", verify(t))
