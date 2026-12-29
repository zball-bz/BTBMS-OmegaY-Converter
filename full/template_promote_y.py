"""Y 双裸实头直接升层。几何步骤不调用分列或普通正规化。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from full import strong as st, double_code as dc, weak_y as wy, graft_y as gy
from full import template_y_weak as yy, ordinal_y as oy

P=st.BASE+(4,)


@dataclass(frozen=True,order=True)
class Layer:
    kids: tuple
    ordinary: tuple


def _owner(t,j):
    return next(a for a in reversed(t[:j]) if a<t[j])


def _stop(t,j,m):
    while j<len(t) and t[j]>m:
        j+=1
    return j


def _events(t,start):
    j=start
    while j<len(t):
        m=_owner(t,j)
        if t[j]==m+1:
            z=_stop(t,j,m)
            yield j,z,1
            j=z
        else:
            yield j,j+1,t[j]-m
            j+=1


def internal(t):
    return t[:3]==P and st._internal(t,*wy.packed(t,False))


def level_word(t):
    return (t[:3]==P and all(x>=7 for x in t[3:])
            and all(delta!=2 for i,j,delta in _events(t,3)) and internal(t))


@lru_cache(maxsize=8192)
def rise(d):
    """把首位 4 的一个字母装成 7 的直接孩子。"""
    if not d or d[0]!=4 or any(v<=4 for v in d[1:]):
        raise ValueError("需要以 4 开头的单块")
    a=wy.encode(st.BASE+d,check=False)
    result=list(a[:3])
    for c in a[2:]:
        result.append(c[:2]+(c[1],)+tuple(wy.moved(v,2,1) for v in c[2:]))
    return wy.decode(tuple(result))[3:]


@lru_cache(maxsize=8192)
def lower(d):
    """把 7 块还原到 4 块。"""
    if not d or d[0]!=7 or any(x<=7 for x in d[1:]):
        raise ValueError("需要首数为 7 的单块")
    a=wy.encode(P+d,check=False)
    result=list(a[:2])
    for c in a[3:]:
        if c[2]!=c[1] or any(any(z==2 for z,_ in wy.pairs(v)) for v in c[3:]):
            raise ValueError("不能删除第 2 位")
        result.append(c[:2]+tuple(wy.moved(v,3,-1) for v in c[3:]))
    return wy.decode(tuple(result))[2:]


def hat(t):
    """t=(1,2,4,全部>7)，返回下一层的 4 块。"""
    if t==P:
        return ()
    i,j,delta=next(reversed(list(_events(t,3))))
    return t[2:-1]+(t[-1]-1,) if delta==3 else t[2:]


def demand(d):
    """d 是任意许可的双裸字母。返回会被它吸收的最小全高前缀，含 124。"""
    if len(d)==1 or d[1]<=7:
        return P
    t=st.BASE+d
    for i,j,delta in _events(t,3):
        if t[i]<=7:return t[:i]
        if delta==2:return t[:i]+(t[i]+1,)
    return t


def encode(t,*,check=True):
    if check and not level_word(t):
        raise ValueError("输入不属于 124 的升层词")
    cuts=[i for i,x in enumerate(t) if x==7]+[len(t)]
    h=hat(t[:cuts[0]])
    rest=tuple(lower(t[i:j]) for i,j in zip(cuts,cuts[1:]))
    return ((h,) if h and (not rest or h>=rest[0]) else ())+rest


def decode(c,*,check=True):
    if not c:
        return P
    if check and (any(u<v for u,v in zip(c,c[1:])) or any(st.least(d) is None for d in c)):
        raise ValueError("需要许可双裸字母的非增词")
    t=demand(c[0])
    if hat(t)==c[0]:
        c=c[1:]
    return t+tuple(v for d in c for v in rise(d))


def cut(h):
    """从一枚首段 h=(4,≥7,...) 抽出所有高弱区，返回带 124 前缀的码。"""
    if not h or h[0]!=4 or any(x<7 for x in h[1:]):
        raise ValueError("须为双裸实头")
    t=st.BASE+h
    out=list(P)
    j=3
    while j<len(t):
        m=_owner(t,j)
        if t[j]>=m+3:
            out.append(t[j])
            j+=1
            continue
        kids=[]
        while j<len(t) and t[j]==m+2:
            right=_stop(t,j+1,m+2)
            kids.append(tuple(x-m+2 for x in t[j:right]))
            j=right
        if any(a<b for a,b in zip(kids,kids[1:])):
            raise ValueError("同胞次序错误")
        right=_stop(t,j,m)
        z=(1,)+tuple(x-m+1 for x in t[j:right])
        if not gy.thin_standard(z):
            raise ValueError("普通尾不是相对标准薄词")
        out.append(yy.Weak(m,Layer(tuple(kids),oy.log_omega(z))))
        j=right
    return tuple(out)


def join(g):
    out=[]
    for a in g:
        if isinstance(a,yy.Weak):
            for kid in a.name.kids:
                out.extend(v+a.owner-2 for v in kid)
            out.extend(v+a.owner-1 for v in gy.thin_power(a.name.ordinary)[1:])
        else:
            out.append(a)
    return tuple(out[2:])


def skeleton(g):
    """升到上一层，输出双裸词的码。各弱区暂用**整个名字**的正整数名次。"""
    z=yy.thin_build(g,yy.finite_thin_labels(g))
    return encode(z)


def restore(g):
    """从上一层的双裸词得到带名位置，弱区名为上层普通标准表。"""
    return yy.code(decode(g),check=False)


def admits(h):
    try:
        g=cut(h)
        if join(g)!=h:
            return False
        if any(e>=h or st.least(e) is None for w in yy.names(g) for e in w.kids):
            return False
        t=yy.thin_build(g,yy.finite_thin_labels(g))
        return level_word(t)
    except (ValueError,IndexError,StopIteration):
        return False


def higher_solid(h):
    """高 ε 叶只按实块编号。返回压缩上层双裸词、旧叶及实块名表。"""
    from full import template_y_weak_epsilon as ep
    g=cut(h)
    ws=set(yy.names(g))
    table={e:gy.unweak(e) for w in ws for e in w.kids}
    tails={w.ordinary for w in ws}|{v for f,v in table.values()}
    cnfs={v:ep.cnf(v,"y") for v in tails}
    old=tuple(sorted({z for a in cnfs.values() for z in ep.leaves(a)}))
    high=tuple(sorted({f for f,v in table.values()}))
    earlier={z:ep.epsilon(j,"y") for j,z in enumerate(old)}
    later={f:ep.epsilon(len(old)+j,"y") for j,f in enumerate(high)}
    rebound={v:ep.restore_cnf(t,"y",earlier) for v,t in cnfs.items()}
    def charge(w):
        out=()
        for e in w.kids:
            f,v=table[e]
            out+=oy.exp_omega(later[f]+rebound[v])
        return out+rebound[w.ordinary]
    u=yy.build(yy.relabel(g,{w:charge(w) for w in ws}))
    return encode(u),old,high


def unroll(c,old,high):
    from full import template_y_weak_epsilon as ep
    from full import blocks
    g=restore(c)
    low={ep.epsilon(i,"y"):x for i,x in enumerate(old)}
    tags={ep.epsilon(i+len(old),"y"):x for i,x in enumerate(high)}
    def restore_old(u):
        v=ep.cnf(u,"y")
        if set(ep.leaves(v))-low.keys():raise ValueError("旧尾含有高名")
        return ep.restore_cnf(v,"y",low)
    def parse(v):
        kids=[]
        parts=blocks.split_y(v)
        j=0
        while j<len(parts):
            x=oy.log_omega(oy.thin(parts[j]))
            if not x:break
            z=blocks.split_y(x,check=False)[0]
            if z not in tags:break
            kids.append(gy.weak(tags[z],restore_old(x[len(z):])))
            j+=1
        return Layer(tuple(kids),restore_old(blocks.pack_y(parts[j:])))
    return join(yy.relabel(g,{v:parse(v) for v in set(yy.names(g))}))


if __name__=="__main__":
    from argparse import ArgumentParser
    p=ArgumentParser(description=__doc__)
    p.add_argument("head",help="从 4 起的实头，用逗号分隔")
    h=tuple(map(int,p.parse_args().head.split(",")))
    if not admits(h):p.error("实头不许可")
    c,old,high=higher_solid(h)
    print("上层双裸词",c)
    print("上层强词",dc.decode(False,c))
    print("旧叶",old,"新增高叶",high)
    print("反读",unroll(c,old,high))
