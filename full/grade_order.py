"""在压缩的 BT 次数表上，纯价和带尾价格可用两种独立的名次。"""
from __future__ import annotations
from full import grades as gr
from full.embedding import bt_standard,LIMIT


def marks(g):
    """正偶数 2d 为纯 Δ^d，奇数 2d+1 为 Δ^d 带非空尾。0 是裸槽。"""
    for c in g:
        for _,(d,v) in c:
            yield 2*d+int(bool(v))
            yield from marks(v)


def contract_order(names):
    """保序保奇偶地压到最短名次间隔。"""
    out={0:0}
    j=0
    for i in sorted(set(names)-{0}):
        j+=1+int((i-j)%2==0)
        out[i]=j
    return out


def rename(g,table):
    return tuple(tuple((p,(table[2*d+int(bool(v))]//2,rename(v,table))) for p,(d,v) in c)for c in g)


def assign(t,table,*,check=True):
    g=gr.encode(t,check=check)
    names=sorted({0,*marks(g)})
    zs=[table[i] for i in names]
    if (zs[0]!=0 or any(a>=b for a,b in zip(zs,zs[1:])) or
        any(type(z)!=int or (z-i)%2 for i,z in zip(names,zs))):
        raise ValueError("要求保零、保奇偶的严格递增换名")
    return gr.decode(rename(g,table))


def mixed(t, pure, open_, *,check=True):
    names=set(marks(gr.encode(t,check=check)))|{0}
    table={i: 2*open_(i//2)+1 if i%2 else 2*pure(i//2) for i in names}
    return assign(t,table,check=False)


def right(t,phi,*,check=True):
    return mixed(t,phi,lambda d:phi(d+1)-1,check=check)


def compressed(t,*,check=True):
    g=gr.encode(t,check=check)
    return gr.decode(rename(g,contract_order(marks(g))))
