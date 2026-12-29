"""八位词反向估计中的物理链、逐槽界与主辅区间核对。"""
from __future__ import annotations
from random import Random
from collections import Counter
from low.native_bt import _word,_prefix,show_bt,bt_step
from full import weak_y as w
from full.embedding import bt_standard
from experimental import a_exact as A
from experimental.strong_anchors import K
from experimental.ledge_port import Port,H,F


def audit(b,d,n,result):
    def go(f,st,level):
        a=list(st)
        for i,c in enumerate(f):
            x=len(a)
            L=K(x,x)*d
            D=L+K(x,x)
            full=bool(c and c[-1][1]==D)
            z=c[-1][0] if full else -1
            u=A.length(f,x,i,z,d)if full else 0
            assert u<=n
            depth=0
            hs=[]
            for j,(p,h) in enumerate(c):
                hs.append(h)
                result["slots"]+=1
                assert h<D or h==D and j+1==len(c)and not a[p][0]
                if not a[p][0]:continue
                top=L+K(x,p)
                result["narrow"]+=1
                assert max(hs)<=top
                if top in hs:
                    suffix=hs[hs.index(top)+1:]
                    assert all(t<=L for t in suffix)
                    if L in suffix:
                        assert suffix[-1]==L and suffix.count(L)==1
                        result["equal"]+=1
                        q=a[p][1]
                        if j+1<len(c):
                            assert c[j+1][0]<=q
                            if c[j+1]==(q,D):
                                assert u<a[p][2]
                                depth=1+a[p][3]
                                assert depth<=n
                                result["exact"]+=1
                                result["virtual"]+=int(c[:-1]!=A.cost(d,x,p))
                                result["inner"]+=int(bool(level))
            a.append((full,z,u,depth))
            for p,h in c:
                if h:go(h,a,level+1)
    go(b,[],0)


def physical(n=350,degrees=3,seed=4176):
    rng=Random(seed)
    result=Counter()
    for d in range(1,degrees+1):
        cap=A.bound(d)
        assert bt_standard(cap)
        assert w.standard(A.point(d))
        for b0 in range(n):
            r=1+b0%7
            b=A.tower(d,r)
            assert b==bt_step(cap,r)
            path=[]
            for _ in range(55):
                if not b:break
                result["tables"]+=1
                try:audit(b,d,r,result)
                except Exception:
                    print(d,r,path,show_bt(b)[:550])
                    raise
                j=rng.choice([0,0,0,1,1,1,2,3,3,4])
                b=bt_step(b,j)
                path.append(j)
                size=len(tuple(_word(b)))
                if size>1450:break
                if size>250 or (size>6 and rng.random()<.16):
                    u=rng.randint(max(2,size//4),size-1)
                    b=_prefix(b,u)
                    path.append(-u)
    return result


def port(d,gates,n):
    m=gates+2
    c=9
    q=c+1
    u=q+2+2*gates
    p=Port.begin(d,m)
    assert u+2==len(p.es)+(c-4)-1
    script=[(4,c,H(4,d)),(q,u,F(c,q,d))]
    script+=[(u+i,u+i+1,H(c,d)) for i in range(n)]
    a=u+n
    b=a+(u-q)
    z=p.run(script,a)
    E=z.es
    assert E[b][c]==H(c,d)
    assert E[a+1][a]==H(c,d)
    assert E[b][a]==F(c,a,d)
    assert E[a][q]==w.extend(H(c,d),q,d-1)
    for i in range(gates):
        x=q+2*(1+i)
        amt=w.extend(F(c,q,d),x,d-1)
        assert E[x][q]==F(c,q,d)
        assert E[a][x]>=amt and E[b][x]>=amt
    for i in range(u,u+n):
        assert E[b][i]>=F(c,i,d)
        assert E[a][i]>=F(c,i,d)
    return len(z.y)


def ports(degrees=2,maxgates=3,pushes=4):
    stats=Counter()
    for d in range(1,degrees+1):
        for g in range(1,maxgates+1):
            for n in range(1,pushes+1):
                stats['maximum']=max(stats['maximum'],port(d,g,n))
                stats['examples']+=1
                stats['gates']+=g
                stats['active']+=n
    return stats

if __name__=='__main__':
    import sys
    print(globals()[sys.argv[1]](*map(int,sys.argv[2:])))

