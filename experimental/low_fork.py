"""(1,3,5) 和 (1,3,6) 的真实同列换父上界，以及两个实父的传递条件。"""
from __future__ import annotations

from collections import Counter
from random import Random

from experimental import m_open as op
from full import grades as gr, weak_y as w
from full.embedding import bt_standard
from low.native_bt import bt_step, reachable, _prefix, _word

bare=gr.BARE

def K(x,p):
    return (0,(((x,bare),(p,bare)),))


def named(p):
    return op.named(p,0)


def target(which):
    if which not in(5,6):raise ValueError("本处末位为 5 或 6")
    return ((),((0,K(1,0)),(0,bare)),((1,K(2,0)),(which-5,bare)))


def actual(which):
    return gr.decode(target(which))


def price(h):
    if not h:return ()
    p,d=h[0][1:]
    assert len(h)==2 and d<=1
    return (named(p),)+(bare,)*d


def coverage(y,f):
    a=w.encode(y,check=False)
    assert len(y)==len(f)
    nodes=[]
    for x,c in enumerate(f):
        z=()
        rec=[]
        if c:assert c[0][1]!=bare
        for p,h in c:
            z=op.add(z,op.key(x,h))
            rec.append((p,z))
        nodes.append(rec)
        for i,h in enumerate(a[x]):
            if not h:continue
            V=price(h)
            j=x
            while j>i:j=next((p for p,v in nodes[j]if v>=V),-1)
            assert j==i,(x,i,h,V,y,op.disp(f))
    return a,nodes


def move(y,f,n,cert=True):
    a,nodes=coverage(y,f)
    x=len(y)-1
    c=w.bad_root(a[x])
    v=w.step(y,n,check=False)
    if c<0 or not n:return v,f[:-1]
    b=w.encode(v,check=False)
    Q=max(price(b[x][i])for i in range(c,x))
    assert Q<price(a[x][c])
    j=next(j for j,(p,V)in enumerate(nodes[-1])if V>Q)
    p=nodes[-1][j][0]
    keep=f[-1][:j]
    if Q and (not j or nodes[-1][j-1][1]!=Q):
        assert len(Q)==1
        keep+=((p,op.unkey(x,Q[0])),)
    cap=f[:-1]+(keep+((c,bare),),)
    if cert:assert reachable(gr.decode(f),gr.decode(cap)),(op.disp(f),op.disp(cap))
    F=gr.step(cap,n)
    assert F<f
    coverage(v,F)
    return v,F


def aliases(f,stats,start=0,full=None,mode=6):
    if full is None:full={}
    for x,c in enumerate(f,start):
        tag=()
        for i,(p,h)in enumerate(c):
            tag=op.add(tag,gr.key(h,x))
            assert tag<=(named(p),bare)
            if p in full:
                q,k=full[p]
                assert tag<=(named(q),)
                if tag==(named(q),):
                    stats['tie']+=1
                    if i+1<len(c):
                        assert c[i+1:]==((q,bare),)
                        assert mode==6
                        assert k
            if h[1]:
                aliases(h[1],stats,x+1,full.copy(),mode)
            stats['slots']+=1
            if start:stats['inner']+=1
            if tag==(named(p),bare):
                assert i+1==len(c)
                n=0
                while x-start+n+1<len(f) and f[x-start+n+1]==((x+n,K(x+n+1,p)),(p,bare)):
                    n+=1
                if mode==5:assert not n
                full[x]=(p,n)
                stats['full']+=1
                stats['longest']=max(stats['longest'],n)
                if i and c[i-1][0]in full:
                    t=c[i-1][0]
                    assert full[t][0]==p and full[t][1]>n


def test(count=100,seed=25):
    rng=Random(seed)
    stat=Counter()
    for mode in (5,6):
        Z=actual(mode)
        assert bt_standard(Z)
        for j in range(1,7):
            y0=w.step((1,3,mode),j)
            f0=gr.step(target(mode),j)
            assert gr.decode(f0)==bt_step(Z,j)
            coverage(y0,f0)
            for rep in range(count):
                y,f=y0,f0
                u=gr.decode(f)
                for _ in range(60):
                    if not y:break
                    n=0 if len(y)>22 else rng.choice([0,0,0,1,1,2])
                    y,f=move(y,f,n,not rep%12)
                    stat['y_steps']+=1
                for _ in range(50):
                    if not u:break
                    stats=Counter()
                    aliases(gr.encode(u,check=False),stats,mode=mode)
                    assert stats['longest']<=j
                    del stats['longest']
                    stat.update(stats)
                    stat['b_steps']+=1
                    u=bt_step(u,rng.choice([0,0,1,1,2,3]))
                    size=len(tuple(_word(u)))
                    if size>1200:break
                    if size>=70 or size>5 and rng.random()<.07:u=_prefix(u,rng.randint(1,size))
    return stat


if __name__=='__main__':
    import sys
    print(test(*map(int,sys.argv[1:])))
