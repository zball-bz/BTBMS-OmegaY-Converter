"""逐槽界、末键紧邻深度和控制点换位的有限检查。"""
from __future__ import annotations
from random import Random
from collections import Counter
from low.native_bt import _word,_prefix,show_bt,bt_step
from full import weak_y as w
from full.embedding import bt_standard
from full.normal_y import normalize
from experimental import v_exact as V
from experimental.strong_anchors import K
from experimental.ledge_v_port import _run,_lower,_match,_fire,_shift,raw


def audit(b,d,r,result):
    def go(f,st,level):
        a=list(st)
        for i,c in enumerate(f):
            x=len(a)
            u=V.length(f,x,i,d)
            assert u<=r,(x,u,r)
            closed=not c or len(c)==1 and not c[0][1]
            first=1 if c and not c[0][1] else 0
            oldest=u if closed else a[c[first][0]][1]
            assert u<=oldest,(x,u,oldest)
            a.append((u,oldest))
            L=K(x,x)*d
            hs=[]
            for j,(p,h) in enumerate(c):
                hs.append(h)
                top=L+K(x,p)
                result["slots"]+=1
                assert max(hs)<=top
                if top in hs:
                    suffix=hs[hs.index(top)+1:]
                    assert all(z<=L for z in suffix)
                    if L in suffix:
                        assert suffix[-1]==L and suffix.count(L)==1
                        assert j+1==len(c)
                        assert u<a[p][0],(show_bt(b),x,u,p,a[p])
                        result["full"]+=1
                        result["virtual"]+=int(c!=V.cost(d,x,p))
                        result["inner"]+=int(bool(level))
                if h:go(h,a,level+1)
    go(b,[],0)


def physical(n=350,degrees=3,seed=3146):
    rng=Random(seed)
    result=Counter()
    for d in range(1,degrees+1):
        cap=V.bound(d)
        assert bt_standard(cap)
        assert normalize(raw(d))==V.point(d)
        for b0 in range(n):
            r=1+b0%7
            b=V.tower(d,r)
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
                if size>1140:break
                if size>210 or (size>6 and rng.random()<.16):
                    u=rng.randint(max(2,size//4),size-1)
                    b=_prefix(b,u)
                    path.append(-u)
    return result


def transfer(d,gates,push):
    """把 q 支持的门证据和 q 的辅助区一起运到 q 以前，另造一个或多个首指标。"""
    q=5
    e=gates
    terminal=q+2*(e+1)
    m=(terminal+1)//2
    y=_run(raw(d),m)
    E=w.encode(y[:-1],check=False)
    assert terminal==len(E)-3
    y=y[:-1]+(y[-2]+2,)
    f=tuple(range(len(E)))
    x=len(y)-1
    width=x-w.cut(y,check=False)[2]
    count=push+1
    rail=[x+i*width for i in range(count+1)]
    y=_run(y,count+1)[:rail[-1]+1]
    def prepare(c,u,h):
        nonlocal f,E,y,rail
        _match(E,y,f)
        v=_lower(y,f[c],f[u],_shift(h,f))
        size=rail[-1]-f[c]
        E=_fire(E,c,u,h)
        f=f[:u]+tuple(i+size for i in f[c:])
        rail=[i+size for i in rail[:-1]]
        y=_run(v,1)[:rail[-1]+1]
        _match(E,y,f)
    prepare(q,terminal,w.extend((),q,d))
    old=terminal
    end=terminal+(terminal-q)
    assert E[old][q]==w.extend((),q,d-1)
    keys=[]
    for i in range(e):
        r=q+2*(i+1)
        keys.append((r,w.extend(w.extend((),q,d),r,d-1)))
    for i in range(push):
        prepare(old,old+1,w.extend((),old,d+1))
        old+=1
        end+=1
    for i,h in keys:
        assert E[i][q]==w.extend((),q,d)
        for j in (old,end):
            assert E[j][i]>=h
    for i in range(terminal,old):
        assert E[end][i]==w.extend((),i,d)
        assert E[old][i]==w.extend((),i,d)
    assert E[end][old]==w.extend((),old,d)
    assert E[old+1][old]==w.extend((),old,d+1)
    for i in [q,old,*(i for i,_ in keys),*range(terminal,old)]:assert w.encode(y,check=False)[-1][f[i]]
    return len(y)


def ports(degrees=3,maxgates=4,pushes=4):
    c=Counter()
    for i in range(1,degrees+1):
        for j in range(1,maxgates+1):
            for k in range(1,pushes+1):
                c['max_length']=max(c['max_length'],transfer(i,j,k))
                c['examples']+=1
                c['active']+=k
                c['gates']+=j
    return c


if __name__=='__main__':
    import sys
    print(globals()[sys.argv[1]](*map(int,sys.argv[2:])))

