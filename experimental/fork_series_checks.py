"""多组余键比较、早界的完整保留条件与最后一组的后体测试。"""
from __future__ import annotations
from random import Random
from collections import Counter
from functools import lru_cache
from experimental.fork_series_cover import samples,word,one
from experimental.fork_series import G,gr,B,Series
from experimental.fork_neighbor_checks import val
from experimental import m_open as o
from full import raw_steps as raw
from low.native_bt import bt_step,_prefix,_word

def following(tree,z):
    return tuple(r for q,r in tree[0] if q==z)if tree and tree[0] and tree[0][0][0]==z else ()

def tail_bound(z,p,d,n):
    return ((d,(((z+1,B),(p,B)),)),)+word((d,)*n)

@lru_cache(maxsize=32768)
def caps(v,n,p):
    blocks=v.blocks+(v.end,)*n if v.end else v.blocks
    r=[(G(v.d,p),)if v.end and not v.end.high(v.d) else ()]
    for k in range(1,len(blocks)+1):
        t=[]
        old=None
        for a in blocks[-k:]:
            old=p+len(t)
            t.extend(a.fees(v.d,old))
        z=p+len(t)
        if v.end is None:t.append(tuple((z,h)for h in tail_bound(z,old,v.d,n)))
        elif not v.end.high(v.d):t.append(G(v.d,z))
        r.append(tuple(t))
    assert all(a<b for a,b in zip(r,r[1:]))
    return tuple(r)

def physical(f,v,n,stats,stack=()):
    chain=v.blocks+(v.end,)*n if v.end else v.blocks
    start=len(stack)
    stack=list(stack)
    for i,c in enumerate(f):
        x=i+start
        j=i+1
        while j<len(f)and f[j]and f[j][0][0]>=x:j+=1
        body=f[i+1:j]
        bounds=caps(v,n,x)
        assert body<=bounds[-1],(v,n,x,body)
        if not v.end and body[:1]<(G(v.d,x),):k=0
        else:k=next(k for k,b in enumerate(bounds)if body<=b)
        stack.append([k,None])
        stats['positions']+=1
        z=()
        for no,(p,r) in enumerate(c):
            z=o.add(z,gr.key(r,x))
            C=val(v.d,v.d,p)+(B,)
            pc=stack[p][0]
            local=chain[-pc]if pc else None
            cap=val(v.d,v.d,p)+word(local.tail) if local and local.high(v.d) else C
            assert z<=cap
            stats['charges']+=1
            for t in range(max(1,pc),len(chain)+1):
                q=chain[-t]
                if q.high(v.d)and z==val(v.d,v.d,p)+word(q.tail):
                    assert no+1==len(c)
                    assert k<t
                    if t==1 and v.end is None:
                        assert following(body,x)<=tail_bound(x,p,v.d,n)
                    else:assert body<=bounds[t-1]
                    stats['crest']+=1
            if z==C and (not local or not local.high(v.d)):
                assert no+1==len(c)
                assert pc or v.end
                assert body<=gr._move(caps(v,n,p)[pc][1:],lambda a:a if a<=p else a+x-p-1),(x,p,v,n,k,stack[p],body)
                stack[-1][1]=p
                stats['saturated']+=1
            g=stack[p][1]
            if g is not None:
                u=stack[g][0]
                assert u>0
                for t in range(u,len(chain)+1):
                    q=chain[-t]
                    if q.high(v.d):continue
                    E=val(v.d,q.h,g)+word(q.tail)
                    assert z<=E
                    stats['scope']+=1
                    if z==E:
                        rest=c[no+1:]
                        assert all(b==g for b,_ in rest)
                        D=E
                        for _,r1 in rest:D=o.add(D,gr.key(r1,x))
                        assert D<=max(E,val(v.d,q.r,g))
                        if D==max(E,val(v.d,q.r,g)):
                            assert k<t
                            stats['drop']+=1
                            if t==1 and v.end is None:
                                assert following(body,x)<=tail_bound(x,g,v.d,n)
                                stats['last']+=1
                            elif v.end is not None or t>1:
                                assert body<=bounds[t-1]
                            if c[0][0]!=p:stats['switch']+=1
                        else:stats['short']+=1
            if r[1]:physical(r[1],v,n,stats,stack)

def sweep(d=2,count=30,seed=730):
    st=Counter()
    rng=Random(seed)
    for v in samples(d,count,3,seed):
        st['forms']+=1
        for n in range(0 if v.end else 1,4):
            if not v.end:n+=len(v.blocks[-1].tail)+1
            root=bt_step(v.bt(),n)
            assert gr.encode(root)==((),)+caps(v,n,0)[-1],v
            for _ in range(4):
                b=root
                for i in range(40):
                    if not b:break
                    physical(gr.encode(b,check=False),v,n,st)
                    st['states']+=1
                    b=bt_step(b,rng.choice((0,0,1,1,2,3)))
                    length=len(tuple(_word(b)))
                    if length>1000:break
                    if length>100 or length>8 and rng.random()<.08:
                        b=_prefix(b,rng.randint(1,length-1))
    return dict(st)
if __name__=='__main__':
    import sys
    print(sweep(*map(int,sys.argv[1:])))
