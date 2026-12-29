"""下降的根价后仍然重复整个后体。实链、两次移低和窗口复位。"""
from __future__ import annotations
from collections import Counter
from functools import lru_cache
from random import Random
from full import raw_steps as raw
from low.native_bt import _word, _prefix, bt_step
from experimental.m_open import add
try:
    from experimental.fan_drop import inputs,Drop,gr,w,plus,prefix,suffix
except ModuleNotFoundError:
    from fan_drop import inputs,Drop,gr,w,plus,prefix,suffix


def sequence(q):
    v=q.v
    shape=q.form()
    W=q.W
    S=v.fees[q.c]
    return S,max(S,W)


@lru_cache(maxsize=8192)
def template(q,n):
    """固定 b 份以后的真实后体，含最后完整体。"""
    return gr.step(q.form(),n)[q.c+1:]


def remodel(seq,b,x):
    a=len(b)
    return gr._move(seq,lambda t:b[t]if t<a else x+t-a)


def remap(T,x,seq):
    return tuple((T[a],gr.key((b,gr._move(c,lambda u:T[u]if u<len(T)else x+u-len(T))),x))for a,(b,c)in seq)


@lru_cache(maxsize=16384)
def bound(q,n,ns):
    """ns 为至当前控制位以前的早名。"""
    stage=len(ns)-1
    c=q.c
    f=gr.step(q.form(),n)
    horizon=f[stage+1:] if stage<c else f[c+1:]
    return remodel(horizon,ns[:-1],ns[-1])


@lru_cache(maxsize=16384)
def fee(q,path,n):
    k=len(path)-1
    f=gr.step(q.form(),n)
    col=f[k+1]
    end=next((i for i,(r,_)in enumerate(col) if r!=k),len(col))
    price=tuple(h for _,h in remap(path,len(path),col[:end]))
    tail=remap(path,len(path),col[end:])
    return price,tail


def pos(key,path,B,threshold=-1):
    for i,b in enumerate(B):
        if b[0]==path[threshold]and b[1]==key:return i
    return None


def actual(q,b,f,counters,stack=()):
    c=q.c;v=q.v
    E=v.fees[0]
    n=len(stack)
    stack=list(stack)
    for j,col in enumerate(f):
        x=n+j
        stop=next((u for u in range(j+1,len(f))if not f[u]or f[u][0][0]<x),len(f))
        body=f[j+1:stop]
        assert body<=bound(q,b,(x,))
        links=[((x,),b)]
        stack.append(links)
        far=()
        for i,(p,h)in enumerate(col):
            far=add(far,gr.key(h,x))
            counters['slots']+=1
            if n:counters['inner']+=1
            for path,times in stack[p]:
                level=len(path)-1
                if level==v.m and not times:
                    # R_0 ends at the last body point, with no ordinary child.
                    assert far<=((0,()),)*2
                    counters['empty']+=1
                    continue
                price,tail=fee(q,path,times)
                assert far<=price,(q.label(),path,times,far,price)
                if far!=price:continue
                real=tuple((t,gr.key(r,x))for t,r in col[i+1:])
                assert real<=tail,(q.label(),path,times,real,tail)
                counters['match']+=1
                if col[0][0]!=p:counters['switch']+=1
                if real!=tail:continue
                k=path+(x,)
                if level+1<c:
                    assert body<=bound(q,b,k)
                    links.append((k,b))
                elif level+1==c:
                    if level==0 or times==b:
                        l=next((i for i in range(b+1)if body<=bound(q,i,k)),None)
                        assert l is not None
                        links.append((k,l))
                        counters['bound']+=1
                elif level<v.m:
                    D=gr.step(q.form(),times)[level+2:]
                    D=remodel(D,k[:-1],k[-1])
                    assert body<=D,(q.label(),path,times)
                    links.append((k,times))
                else:
                    k=path[:c]+(x,)
                    assert body<=bound(q,times-1,k),(q.label(),path,times,'drop',x)
                    links.append((k,times-1))
                    counters['drops']+=1
            if h[1]:actual(q,b,h[1],counters,stack)


def under(a,c,d):
    return raw.Lookup(a).floor(c,d,True)


def move_test(q,out):
    k=q.k;m=q.v.m;c=q.c
    # 在使用的界以前保留一份，以便核对同价的早证书。
    width=q.v.width-q.yroot+1
    n=10+q.v.d
    a=raw.step(q.table(),n)
    p=0;H=plus((),p,q.v.d+1)
    guards=tuple(q.yroot+i*width for i in range(n+1))
    a=a[:guards[-1]+1]
    x=guards[1];t=x+1
    mu=a[t][x]
    theta=a[-1][x]
    assert theta==under(a,x,mu) and theta
    p0=guards[0]
    def moved(price,u,j):return w.moved(price,u,j)
    assert mu==moved(a[p0+1][p0],p0,width)
    later=guards[2:]
    if k:
        # x 是边界，第一块使用价格 θ(x)，余轴使用它的真延长。
        A=[]
        for i in range(k-1):
            h=plus(A[-1][1] if A else theta,later[i],k-2-i)
            assert h<theta and a[-1][later[i]]>=h and raw.Lookup(a).available(later[i],h)
            A.append((later[i],h))
        left,right,z0=raw.insert(a,later,x,theta)
        xx=z0(x)
        assert all(u<xx and left[xx][u]>=h for u,h in A)
        # 原 x 的高入边仍在，离开后用新 x 的完整 μ 补一个 θ 首块。
        late=z0(t)
        after,guards2,q2=raw.insert(left,right,xx,left[late][xx],late)
        assert after[-1][xx]==left[-1][xx]
        assert all(after[-1][u]>=h for u,h in A)
        assert max((u for u,h in A),default=x)<xx<q2(xx)
        out['early_extension']+=1
    else:
        # 旧 θ 证书对 c 后的第一辅助位同价传递。
        assert theta==a[-1][p0]
        assert a[x][p0]>=theta and a[t][p0]>=theta
        out['static']+=1
    for l in range(c+1,m+1):
        tip=x+q.v.ends[l]-q.yroot
        cost=a[-1][tip]
        assert cost and cost<mu and a[tip][x]==mu
        b,s,F=raw.insert(a,later,tip,cost)
        d,s2,G=raw.insert(b,s,0,H,F(tip))
        assert d[-1][x]==d[t][x]==mu
        assert d[-1][0]>=plus((),0,q.v.d)
        assert all(d[-1][u]>=a[tip][u]for u in range(1,tip))
        out['restore']+=1
        # 完整 μ 上的任意较晚第一块可送回 x 的前缀。
        if k:
            hz=plus(mu,s2[0],k-1)
            assert raw.Lookup(d).available(s2[0],hz) and d[-1][s2[0]]>=hz
            z,e,f=raw.insert(d,s2,x,mu)
            theta1=moved(theta,x,len(d)-1-x)
            assert s2[0]<f(x)and z[f(x)][s2[0]]>=hz and hz<theta1
            out['unbounded']+=1
        else:
            z,e,f=raw.insert(d,s2,x,mu)
            assert z[f(x)][s2[0]]>=theta
            out['full_static']+=1


def run(D=2,L=1,M=3,cycles=12,seed=381):
    rng=Random(seed);stats=Counter()
    for q in inputs(D,L,M):
        if q.case!='body':continue
        stats['points']+=1
        for b in (1,2,3):
            f=gr.step(q.form(),b)
            for j in range(cycles):
                if len(f)<2:break
                actual(q,b,f,stats)
                stats['tables']+=1
                a=bt_step(gr.decode(f),rng.choice((0,0,1,1,2,3)))
                n=len(tuple(_word(a)))
                if n>1000:break
                if n>200 or n>12 and rng.random()<.18:a=_prefix(a,rng.randrange(2,n))
                f=gr.encode(a,check=False)
    return dict(stats)


def shifts(D=2,L=2,M=2):
    out=Counter()
    for q in inputs(D,L,M):
        if q.case=='body':move_test(q,out)
    return dict(out)


if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))
    print(shifts())
