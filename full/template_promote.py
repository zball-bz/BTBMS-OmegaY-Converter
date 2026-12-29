"""把双裸块的首点当作下一层的空根，抽取所有 [x,0] 与末单裸。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from low.native_bt import _copy, show_bt
from full.embedding import bt_standard
if __package__:
    from . import template_weak as tw, template_support as ts, template_graft as gt
else:
    import template_weak as tw, template_support as ts, template_graft as gt


@dataclass(frozen=True, order=True)
class Layer:
    kids: tuple
    ordinary: tuple


def _zone(f, i, x, base):
    j = i
    while j < len(f) and f[j] and f[j][0][0] >= x:
        j += 1
    if j==i:
        raise ValueError("空子区")
    low = ((x, ()),)
    kids = []
    while i<j and f[i]==low+((0, ()),):
        k = i+1
        while k<j and f[k][0][0] > x:
            k += 1
        r = base+i
        e = (gt.HEAD,)+ts.move(f[i+1:k], r, 1)
        if ts.move(e[1:],1,r)!=f[i+1:k]:
            raise ValueError("子根块含间隙引用")
        kids.append(e)
        i = k
    if i<j and f[i]!=low:
        raise ValueError("低孩子以后又出现了强孩子")
    old = tuple(() if c==low else _copy((c,),0,-base-i)[0] for c in f[i:j])
    if any(z>y for y,z in zip(kids,kids[1:])):
        raise ValueError("同胞未按不增次序排列")
    return j,Layer(tuple(kids),old)


def _extract(f, stack, n):
    i = 0
    out = []
    def lookup(p):
        if p<1 or p>=len(stack) or stack[p] is None:
            raise ValueError("引用旧空根或已删位置")
        return stack[p]
    while i<len(f):
        c=f[i]
        if not c:
            raise ValueError("出现内部空列")
        x=c[0][0]
        if c==((x,()),) or c==((x,()),(0,())):
            j,w=_zone(f,i,x,len(stack)-i)
            out.append(tw.Weak(lookup(x),w))
            stack+=(None,)*(j-i)
            i=j
        else:
            out.append(tuple((lookup(q),_extract(h,stack+(n,),n+1)) for q,h in c))
            stack+=(n,)
            n+=1
            i+=1
    return tuple(out)


@lru_cache(maxsize=8192)
def promote(d):
    if not d or d[0]!=gt.HEAD:
        raise ValueError("须为双裸首块")
    return ts.ROOT+_extract(d[1:],(None,0),1)


def _install(g,stack,n):
    out=[]
    for a in g:
        if isinstance(a,tw.Weak):
            x=stack[a.parent]
            for e in a.name.kids:
                out.append(((x,()),(0,())))
                out.extend(ts.move(e[1:],1,n))
                n+=len(e)
            v=a.name.ordinary
            out.extend(((x,()),) if not c else _copy((c,),0,n)[0] for c in v)
            n+=len(v)
        else:
            out.append(tuple((stack[q],_install(h,stack+(n,),n+1)) for q,h in a))
            n+=1
            stack+=(n-1,)
    return tuple(out)


def install(g):
    if not g or g[0]:
        raise ValueError("须以新空根开始")
    return (gt.HEAD,)+_install(g[1:],(1,),2)


def reduced(g):
    return tw.build(g,tw.finite_labels(g))


@lru_cache(maxsize=8192)
def admits(d):
    """只递归检查真子块及普通材料，用有限实现检查上一层的码。"""
    try:
        g=promote(d)
        if install(g)!=d or not tw.admissible(g):
            return False
        for w in set(tw.names(g)):
            if w.ordinary and not bt_standard(w.ordinary):
                return False
            if any(e>=d or not admits(e) for e in w.kids):
                return False
        return True
    except (IndexError,ValueError):
        return False


def annotate(d):
    g=promote(d)
    print("双裸块",show_bt(ts.ROOT+d))
    print("升层后的有限实现",show_bt(reduced(g)))
    for i,w in enumerate(sorted(set(tw.names(g))),1):
        print("字母",i,tuple(show_bt(ts.ROOT+e) for e in w.kids),show_bt(w.ordinary))
    print("许可",admits(d))


def higher(d):
    """把每个 (子块串,V) 展开为旧 ε 叶及后加的高 ε 叶。返回码和两张名表。"""
    if __package__:
        from . import template_y_weak_epsilon as ep
    else:
        import template_y_weak_epsilon as ep
    g=promote(d)
    ws=set(tw.names(g))
    vs={w:ep.cnf(w.ordinary,"bt") for w in ws}
    old=tuple(sorted({z for v in vs.values() for z in ep.leaves(v)}))
    high=tuple(sorted({e for w in ws for e in w.kids}))
    earlier={z:j for j,z in enumerate(old)}
    later={z:len(old)+j for j,z in enumerate(high)}
    def convert(w):
        t=ep.rename_cnf(vs[w],earlier)
        suffix=(t,) if isinstance(t,ep.Atom) else t
        v=tuple(ep.Atom(later[e]) for e in w.kids)+suffix
        return v[0] if len(v)==1 and isinstance(v[0],ep.Atom) else v
    return tw.relabel(g,{w:convert(w) for w in ws}),old,high


def finite_epsilon(d):
    """非平凡无根部低孩子时，将全部旧叶与高叶共同改成 ε_0,ε_1,... 实现。"""
    if __package__:
        from . import template_y_weak_epsilon as ep
    else:
        import template_y_weak_epsilon as ep
    g,base,high=higher(d)
    return ep.realize(g,"bt",ep.finite_leaves(g,"bt"))


if __name__=="__main__":
    from argparse import ArgumentParser
    from low.native_bt import parse_bt
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("term",help="补入首空根的双裸字母")
    term=parse_bt(parser.parse_args().term)
    if not term or term[0]:
        parser.error("须在最前面放置空根")
    annotate(term[1:])


def strip(e):
    """拆成未挂最外弱尾的实块 f 及普通弱尾 V。"""
    if gt.LOW not in e:
        return e, ()
    kind,f,v=gt.peel(e)
    if kind!="weak":
        raise ValueError("无法取出最外弱尾")
    return f,v


def _powers(t,ep):
    return (t,) if isinstance(t,ep.Atom) else t


def _sum(v,ep):
    return v[0] if len(v)==1 and isinstance(v[0],ep.Atom) else v


def higher_solid(d):
    """每个 e=f[V] 写成 ω^(E_f+ρ(V))，高 ε 叶只为不同的 f 编号。"""
    if __package__:
        from . import template_y_weak_epsilon as ep
    else:
        import template_y_weak_epsilon as ep
    g=promote(d)
    ws=set(tw.names(g))
    table={e:strip(e) for w in ws for e in w.kids}
    tails={w.ordinary for w in ws}|{v for f,v in table.values()}
    cnfs={v:ep.cnf(v,"bt") for v in tails}
    old=tuple(sorted({z for a in cnfs.values() for z in ep.leaves(a)}))
    high=tuple(sorted({f for f,v in table.values()}))
    earlier={z:j for j,z in enumerate(old)}
    later={f:len(old)+j for j,f in enumerate(high)}
    def low(v):
        return _powers(ep.rename_cnf(cnfs[v],earlier),ep)
    def power(e):
        f,v=table[e]
        return _sum((ep.Atom(later[f]),)+low(v),ep)
    def charge(w):
        return _sum(tuple(power(e) for e in w.kids)+low(w.ordinary),ep)
    return tw.relabel(g,{w:charge(w) for w in ws}),old,high


def unpack_solid(g,old,high):
    """higher_solid 的反解。old、high 使用同一批的原名称表。"""
    if __package__:
        from . import template_y_weak_epsilon as ep
    else:
        import template_y_weak_epsilon as ep
    def low(v):
        t=_sum(v,ep)
        if not ep.valid_cnf(t) or any(not 0<=x<len(old) for x in ep.leaves(t)):
            raise ValueError("普通尾内含有高叶或不正规")
        return ep.restore_cnf(t,"bt",dict(enumerate(old)))
    def read(a):
        powers=_powers(a,ep)
        kids=[]
        i=0
        while i<len(powers):
            p=_powers(powers[i],ep)
            if not p or not isinstance(p[0],ep.Atom) or p[0].name<len(old):
                break
            f=high[p[0].name-len(old)]
            v=low(p[1:])
            kids.append(gt.weak(f,v) if v else f)
            i+=1
        return Layer(tuple(kids),low(powers[i:]))
    return install(tw.relabel(g,{a:read(a) for a in set(tw.names(g))}))
