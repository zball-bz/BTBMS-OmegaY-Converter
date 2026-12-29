"""混合高位置的收费栈及两次移低。"""
from __future__ import annotations
from functools import lru_cache
from random import Random
from collections import Counter
from full import raw_steps as raw
from low.native_bt import bt_step,_word,_prefix
from experimental.m_open import add,named
try:
    from experimental.mixed_fork import Mix,Part,points,one,two,w,gr,bare
except ModuleNotFoundError:
    from mixed_fork import Mix,Part,points,one,two,w,gr,bare


@lru_cache(maxsize=8192)
def bound(v,n,x):
    return gr._move(v.code(n)[1:],lambda t:t+x)


@lru_cache(maxsize=32768)
def charge(v,path):
    s=len(path)-1
    x=s+1
    fee=v.fee(0,s)
    rest=v.rows()[s][len(fee):]
    if s==v.m:rest=rest[:-1]
    rem=tuple((path[p],(d,gr._move(f,lambda t:(0,path[t]) if t<x else (1,t-x))))for p,(d,f) in rest)
    # 这里须先按模板改成偏移，再把外名换成实号。
    key=tuple((d,gr._move(f,lambda t:(0,path[t]) if t<x else (1,t-x))) for p,(d,f)in fee)
    return key,rem


def physical(v,n,f,count,stack=()):
    start=len(stack)
    stack=list(stack)
    for z,c in enumerate(f):
        x=z+start
        stop=next((u for u in range(z+1,len(f))if not f[u]or f[u][0][0]<x),len(f))
        body=f[z+1:stop]
        assert body<=bound(v,n,x),(v,n,x)
        length=0
        while True:
            q=v.rows(x+length*(v.m+1))
            k=length*(v.m+1)
            if body[k:k+v.m+1]!=q[:-1]+(q[-1][:-1],):break
            length+=1
        assert length<=n
        stack.append([length,[]])
        count['positions']+=1
        price=()
        for i,(p,h)in enumerate(c):
            price=add(price,gr.key(h,x))
            C=(named(p,v.d),)+(((v.d,()),) if v.d else ())+ (bare,)
            assert price<=C
            count['slots']+=1
            if start:count['inner']+=1
            if price==C:
                assert i+1==len(c)
                count['full']+=1
                stack[x][1].append((p,x))
            for path in stack[p][1]:
                cap,rem=charge(v,path)
                assert price<=cap,(v,path,price,cap)
                if price!=cap:continue
                tail=tuple((q,gr.key(r,x))for q,r in c[i+1:])
                assert tail<=rem,(v,path,tail,rem)
                count['match']+=1
                if c[0][0]!=p:count['transfer']+=1
                if tail==rem:
                    if len(path)<=v.m:
                        stack[x][1].append(path+(x,))
                        count['link']+=1
                    else:
                        assert length<stack[path[0]][0]
                        count['drop']+=1
            if h[1]:physical(v,n,h[1],count,stack)


def run(D=2,L=2,M=3,cycles=25,seed=56352):
    rng=Random(seed)
    out=Counter()
    for v in points(D,L,M,True):
        out['points']+=1
        for n in range(4):
            b=v.code(n)
            for _ in range(cycles):
                if not b:break
                physical(v,n,b,out)
                out['tables']+=1
                u=bt_step(gr.decode(b),rng.choice((0,0,1,1,2,3)))
                size=len(tuple(_word(u)))
                if size>1100:break
                if size>140 or size>8 and rng.random()<.09:
                    u=_prefix(u,rng.randint(1,size-1))
                b=gr.encode(u,check=False)
    return dict(out)


def transport(D=2,L=2,M=3):
    out=Counter()
    for v in points(D,L,M,True):
        step=v.width+1
        p=step
        n=6+v.d
        a=raw.step(v.table(),n)[:n*step+1]
        guards=tuple(range(2*p,n*p+1,p))
        prices=v.layout(p)
        idx=p
        for i,part in enumerate(v.parts):
            previous=idx
            idx+=part.width
            cap=prices[idx-p-1]
            lower=[]
            if i and part.tail:
                H=two(p,part.h,previous,part.h)
                assert H<cap
                lower.append((guards[0],H))
                # 在上一组的末址付款，可将一个较晚的第一块置于新的末址以前。
                old=guards[0]
                B=two(p,part.h,old,part.h)
                tmp,rx,t=raw.insert(a,guards,previous,prices[previous-p-1])
                assert old<t(previous) and tmp[t(previous)][old]>=B
                out['moved_mode']+=1
            if part.tail:
                if part.tail[-1]==0:
                    if part.width>1:
                        lower.append((guards[1],prices[idx-p-2]))
                    else:
                        lower.append((guards[1],one(p,part.h)))
                    out['static']+=1
                else:
                    H=cap
                    for u in range(part.tail[-1]):
                        H=w.extend(H,guards[u],part.tail[-1]-1-u)
                        lower.append((guards[u],H))
                    out['positive']+=1
            elif part.h:
                low=cap
                for u in range(part.h):
                    low=w.extend(low,guards[u],part.h-1-u)
                    lower.append((guards[u],low))
            assert all(h<cap and raw.Lookup(a).available(x,h) and a[-1][x]>=h for x,h in lower)
            b,rs,f=raw.insert(a,guards,idx,cap)
            c,rt,q=raw.insert(b,rs,p,one(p,v.d+1),f(idx))
            new=q(f(p))
            pred=tuple(q(f(t))for t in range(p+1,p+1+v.width))
            for x in (new,)+rt:
                assert c[x][p]>=one(p,v.d)and c[x][idx]
                for u in range(p+1,idx):
                    assert c[x][u]>=prices[u-p-1]
                    out['earlier']+=1
                assert all(c[x][u]>=h for u,h in lower)
            for u in pred:
                assert c[u][new]==one(new,v.d+1)
            for t,h in enumerate(prices,p+1):
                fee=w.moved(w.moved(h,idx,len(a)-1-idx),p,len(b)-1-p)
                assert all(c[q(f(x))][q(f(t))]>=fee for x in guards[:-2])
            out['scripts']+=1
            out['width']=max(out['width'],len(c))
    return dict(out)


if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))
    print(transport())
