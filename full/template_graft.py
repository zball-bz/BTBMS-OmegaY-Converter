"""双裸根块的末弱区与末双裸分解。"""
from __future__ import annotations
from full.embedding import bt_standard
from low.native_bt import _copy, show_bt
try:
    from .template_support import ROOT, InvalidBlock, analyze, blocks, move, place
except ImportError:
    from template_support import ROOT, InvalidBlock, analyze, blocks, move, place

HEAD = ((0, ()), (0, ()))
MIX = ((1, ()), (0, ()))
LOW = ((1, ()),)


def solid(f):
    return bool(f) and f[0]==HEAD and LOW not in f


def last_mixed(f):
    if MIX not in f:
        return None
    k = len(f)-1-f[::-1].index(MIX)
    return (HEAD,)+move(f[k+1:],k+1,1)


def star(f, e):
    if not solid(f) or not e or e[0]!=HEAD:
        raise ValueError("两块都须从双裸开始，前块不含单裸根孩子")
    return f+(MIX,)+move(e[1:],1,len(f)+1)


def weak(f, v):
    if not solid(f):
        raise ValueError("挂接前须为实块")
    return f+tuple(LOW if not c else _copy((c,),0,len(f)+1)[0] for c in v)


def lower(a,d):
    return a==ROOT or blocks(a)[-1]>=d


def can_star(a, f, e, *, check=True):
    """a、a+f 已知真标准，f 是实块。"""
    d=star(f,e)
    u=last_mixed(f)
    if not lower(a,d) or not e<d or (u is not None and u<e):return False
    try:
        v=analyze(e,check)
    except InvalidBlock:
        return False
    return v.minimum<place(a,d)


def can_weak(a, f, v, *, check=True):
    """a、a+f 已知真标准，f 是实块。"""
    d=weak(f,v)
    return lower(a,d) and v<place(a,d) and (not check or bt_standard(v))


def support_floor(v, d):
    """任意标准森林的第一分量上保留 ≥d 的根块。"""
    try:
        from .template_support import floor
    except ImportError:
        from template_support import floor
    if not v:
        return ROOT
    n = next((j for j in range(1, len(v)) if not v[j]), len(v))
    return floor(v[:n], d)


def support_star(f, e, *, check=True):
    d = star(f, e)
    u = last_mixed(f)
    if not e < d or (u is not None and u < e):
        raise InvalidBlock("末双裸的内部比较失败")
    return max(analyze(f, check).minimum, support_floor(analyze(e, check).minimum, d))


def support_weak(f, v, *, check=True):
    if check and not bt_standard(v):
        raise InvalidBlock("末弱区材料不标准")
    d = weak(f, v)
    return max(analyze(f, check).minimum, support_floor(v, d))


def large_base(f):
    """块首是强列，且块末没有自己的单裸直孩子。"""
    return bool(f) and bool(f[0]) and f[0][0][0] == 0 and f[0] != ((0, ()),) and LOW not in f


def previous(f):
    """最后一棵以 [p,0,...,0] 开始的子树，允许任意总宽 m≥2。"""
    for j in range(len(f)-1, 0, -1):
        c = f[j]
        if len(c)>1 and c == LOW + ((0, ()),)*(len(c)-1):
            return (((0, ()),)*len(c),)+move(f[j+1:], j+1, 1)
    return None


def wide_star(f, e):
    if not large_base(f) or not e or len(e[0]) < 2 or e[0] != ((0, ()),)*len(e[0]):
        raise ValueError("须为强块首和总宽至少为二的全裸新根")
    return f + (LOW+e[0][1:],) + move(e[1:], 1, len(f)+1)


def wide_weak(f, v):
    if not large_base(f):
        raise ValueError("须为强块首且未出现单裸直孩子")
    return f+tuple(LOW if not c else _copy((c,),0,len(f)+1)[0] for c in v)


def wide_gate(a, f, e, *, check=True):
    d = wide_star(f, e)
    u = previous(f)
    if not lower(a,d) or not e < d or (u is not None and u<e):
        return False
    try:
        return analyze(e, check).minimum < place(a, d)
    except InvalidBlock:
        return False


def peel(d):
    """取最外一次挂接。返回 (种类, 前块, 材料)，基块的材料为空。"""
    if not d or not all(d) or any(c[0][0] == 0 for c in d[1:]):
        raise InvalidBlock("需要一棵根孩子树")
    if d[0] == ((0, ()),):
        return "base", d, ()
    if LOW in d:
        j = d.index(LOW)
        f = d[:j]
        v = tuple(() if c == LOW else _copy((c,), 0, -j-1)[0] for c in d[j:])
        if wide_weak(f, v) != d:
            raise InvalidBlock("末弱区不能独立改根")
        return "weak", f, v
    e = previous(d)
    if e is not None:
        f = d[:-len(e)]
        if wide_star(f, e) != d:
            raise InvalidBlock("被剪下的子树含非法旧号")
        return "star", f, e
    return "base", d, ()


def recursive_minimum(d):
    """仅在不能继续切开的基块上调用整块算法。"""
    kind, f, arg = peel(d)
    if kind == "base":
        return analyze(d).minimum
    a = recursive_minimum(f)
    if kind == "weak":
        if not bt_standard(arg):
            raise InvalidBlock("末弱区不是标准森林")
        y = arg
    else:
        u = previous(f)
        if not arg < d or (u is not None and u < arg):
            raise InvalidBlock("子根块的次序不合格")
        y = recursive_minimum(arg)
    return max(a, support_floor(y, d))
