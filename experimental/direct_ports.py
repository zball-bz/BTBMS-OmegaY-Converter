"""核验活动右路、严格早价及从旧头再取整个早表。"""
from __future__ import annotations
from collections import Counter
from random import Random
from .direct_words import *
from .direct_checks import probes
from .ridge_port import _clip


@dataclass(frozen=True)
class Frame:
    heads:tuple
    w:tuple
    h:tuple
    q:int
    p:int
    def top(self):return wy.extend((),self.p,self.w[-1])
    def before(self):return tuple(zip(self.heads,self.w[:-1]))


def spine(y,p,old,R):
    frames=[]
    t=wy.encode(y,check=False)
    v=tuple(i for _,i in old)
    o=tuple(i for i,_ in old)
    a=list(t[:p+1])
    while True:
        W,F=R[-1]
        j=fissure(v,W)
        o=o[:j]
        for i in range(j,len(W)):
            v=W[:i]
            h=R[:-1] if i==len(W)-1 else tuple(z for z in R[:-1] if z[0][:i+1]>W[:i+1])
            emit(a,p,v,h)
            q=child(a,p,W[i])
            if i==len(W)-1:frames.append(Frame(o,W,h,q,p))
            o+=(p,)
            p=q
        if not F:break
        R=F;v=W
    assert tuple(a)==t
    return frames


def support(y,frame):
    t=wy.encode(y,check=False)
    r=frame.p
    before=list(t[:r+1])
    for v,k in frame.before():
        assert t[r][v]>=wy.extend((),v,k)
    emit(before,r,frame.w[:-1],frame.h)
    assert tuple(before)==t


def one(z,rng,score,maxsteps=8):
    y=z.y()
    old=()
    root=0
    R=z.rows
    registry=[]
    for i in range(maxsteps):
        if not R or len(y)>110 or max(y)>2**23:break
        score["spines"]+=1
        fs=spine(y,root,old,R)
        score["height"]=max(score["height"],len(fs))
        f=fs[-1]
        j=rng.randint(2,4)
        w=f.q-f.p
        y=wy.step(y,j,check=False)
        b=f.p+j*w
        assert b+w==len(y)
        t,ps=wy._unpack(y,False)
        for k,r,h in registry:
            assert t[b][k]>=r,(k,r,h,t[b][k])
            score["history"]+=1
        for a in fs[:-1]:
            assert a.top()>wy.extend((),0,0)
            for u in range(j+1):
                x=f.p+u*w
                assert t[x][a.p]>=a.top()
                for v,m in a.before():
                    assert t[x][v]>=wy.extend((),v,m)
                score["headers"]+=1
        if f.w[-1]:h0=wy.extend((),f.p,f.w[-1]-1)
        else:h0=wy.extend((),f.heads[-1],f.w[-2])
        assert all(t[f.p+m*w][f.p]>=h0 for m in range(1,j+1))
        if len(fs)==1 or rng.random()<.2:
            support(y,Frame(f.heads,f.w,f.h,0,b))
            root=b
            old=f.before()
            R=f.h
            score["terminal"]+=1
            continue
        a=rng.choice(fs[:-1])
        h=a.top()
        col=_clip(t[:b+1],ps,a.p,b,h,b)
        cap=wy._save(ps[:b],col,check=True)
        assert cap<=y[b]
        y0=y[:b]+(cap,)
        assert wy.cut(y0,check=False)[2]==a.p
        y=wy.step(y0,1,check=False)[:b+a.q-a.p]
        T=wy.encode(y,check=False)
        assert T[:b]==t[:b]
        for v in range(b):
            lim=ps[v].floor(h,strict=True)
            low=min(lim,t[b][v])
            assert low==min(lim,T[b][v])
            if low:registry.append((v,low,h))
            score["cuts"]+=1
        support(y,Frame(a.heads,a.w,a.h,0,b))
        root=b
        old=a.before()
        R=a.h
        score["recover"]+=1
        if not a.w[-1]:score["zero"]+=1
        else:score["positive"]+=1
        score["max"]=max(score["max"],len(y))
    score["cases"]+=1


def test(n=2400,d=3,seed=839):
    rng=Random(seed);known=set();score=Counter()
    for y in probes(rng,n,d):
        if y in known:continue
        z=read(y)
        if not z.rows or any(w==(0,)or w==(0,0)and not u for w,u in z.rows):continue
        if not any(u for w,u in z.rows):continue
        known.add(y)
        try:one(z,rng,score)
        except Exception:
            print(z,y,flush=True);raise
    print(dict(score))


if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))
