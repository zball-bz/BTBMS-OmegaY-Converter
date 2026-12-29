"""多组、任意份活动门的跨档复验。"""
from __future__ import annotations
from random import Random
from collections import Counter
from itertools import combinations_with_replacement
from full import weak_y as wy, calibrated as ca
from full.normal_y import normalize
from full.embedding import bt_standard
from low.native_bt import bt_step,_word,_prefix,show_bt
from experimental import cnf_upper as cn
from experimental.active_points import Active
from experimental.active_cover import Chart,descend,initial
from experimental.strong_anchors import K


def terms(max_degree=5,max_length=3,max_copies=5):
    for m in range(1,max_length+1):
        for u in combinations_with_replacement(range(2,max_degree+1),m):
            for r in range(max_copies+1):
                for level in range(1,u[0]):
                    q=Active(u[::-1],r,level)
                    y,b=q.y(),q.bt()
                    assert wy.standard(y)and bt_standard(b)
                    assert ca.locate(False,y)==ca.locate(True,b)==(q.parent,False)
                    if max(y)<10**11:assert normalize(q.raw())==y
                    for j in range(5):
                        assert bt_step(b,j)==q.run(j)
                    yield q


def transport(count=480,max_degree=4,seed=238,hard=10):
    rng=Random(seed)
    arr=tuple(terms(max_degree,3,4))
    stats=Counter()
    for rep in range(count):
        q=rng.choice(arr)
        n=rng.randrange(4)
        f,b=initial(q,n,check=rng.randrange(hard)==0)
        steps=[]
        for i in range(24):
            if not f.y or len(f.y)>25 or len(tuple(_word(b)))>300:break
            t=None
            if rng.random()<.20 and len(f.y)>1:
                j=rng.randrange(1,len(f.y)+1)
                steps.append(-j)
                f=Chart(f.y[:j],q,f.offset)
                b=b[:f.width]
                f.covers(b)
            m=rng.choice([0,0,0,1,1,1,1,2,2,3])
            if m>1 and len(f.y)>11:m=1
            if f.y[-1]>1:
                stats["marker" if len(f.y)-1 in f.marks else "control"]+=1
            steps.append(m)
            check=rng.randrange(hard)==0
            try:t,a=descend(f,b,m,check=check)
            except Exception:
                print(q,n,steps,f.y,show_bt(b)[:720],flush=True)
                raise
            if check:stats["native"]+=1
            if i>1 and m==1 and len(t.y)>len(f.y) and rng.random()<.46:
                steps.append(-len(f.y))
                t=Chart(t.y[:len(f.y)],q,t.offset)
                a=a[:t.width]
                t.covers(a)
            f,b=t,a
            stats["steps"]+=1
    return stats

def hit(f,x,i,z,q):
    c=i
    d=q.d
    while c+1<len(f):
        host=x+c+1-i
        expected=cn._letters(host,q.head)+((host-1,K(host,host)*d+K(host,host-1)),(host-1,K(host,host)*q.degree))
        if q.copies:expected+=((z,K(host,host)*(d+1)),)
        if f[c+1]!=expected:break
        c+=1
    return c-i


def check_lower(b,q,n,stats):
    def walk(f,st):
        a=list(st)
        cap=cn.word(q.levels)
        P=cap[:-1]
        d=q.d
        l=(2*q.degree,0)
        r=q.copies
        prev=None
        for i,c in enumerate(f):
            x=len(a)
            charge=()
            rows=[]
            jump=0
            for p,h in c:
                stats['slots']+=1
                j=0
                while j<len(h) and h[j]==((x,()),(x,())):j+=1
                if j==len(h):t=(2*j,0)
                else:
                    tail=h[j:]
                    u=tail[0]
                    assert u[0]==(x,())
                    if len(u)==1:t=(2*j+1,-1)
                    else:
                        key=u[1][0]
                        assert key<x
                        t=(2*j+1,key)
                        if tail!=K(x,key):
                            t=(t[0],key,1)
                while charge and charge[-1]<t:charge=charge[:-1]
                charge+=(t,)
                assert charge<=cap
                rows.append((p,charge))
                if a[p][0]==r:
                    stats['restricted']+=1
                    assert charge<=P+((2*d+1,p),l)
            full=bool(c)and charge==cap
            z=c[-1][0]if full else -1
            depth=1+a[z][0] if full else 0
            assert depth<=r
            seq=hit(f,x,i,z,q)if depth==r else None
            if seq is not None:
                assert seq<=n,(q,n,show_bt(b),x,depth,seq)
            for j,(p,v)in enumerate(rows):
                if a[p][0]==r and v==P+((2*d+1,p),l):
                    stats["equal"]+=1
                    if r:
                        if j+1<len(rows):assert rows[j+1][0]<=a[p][1]
                        if not full or j+2!=len(rows) or z!=a[p][1]:continue
                    else:assert j+1==len(rows)
                    assert seq is not None and seq<a[p][2]
                    jump=1+a[p][3]
                    assert jump<=n
                    assert j+1>=2
                    stats["matched"]+=1
                    stats['virtual']+=int(p+1!=x or len(q.levels)!=j)
            a.append((depth,z,seq,jump))
            for _,h in c:
                if h:walk(h,a)
    walk(b,[])


def physical(n=350,max_degree=4,seed=4176):
    rng=Random(seed)
    result=Counter()
    arr=tuple(terms(max_degree,3,5))
    for b0 in range(n):
        q=rng.choice(arr)
        r=1+b0%6
        b=q.run(r)
        path=[]
        for _ in range(48):
            if not b:break
            result["tables"]+=1
            try:check_lower(b,q,r,result)
            except Exception:
                print(q,r,path,show_bt(b)[:850])
                raise
            j=rng.choice([0,0,0,1,1,1,2,3,3,4])
            b=bt_step(b,j)
            path.append(j)
            size=len(tuple(_word(b)))
            if size>2050:break
            if size>380 or (size>6 and rng.random()<.18):
                u=rng.randint(max(2,size//4),size-1)
                b=_prefix(b,u)
                path.append(-u)
    return result

if __name__=='__main__':
    import sys
    print(globals()[sys.argv[1]](*map(int,sys.argv[2:])))

