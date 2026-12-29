"""在低标签里保留重复高用户和弱出边。见 ledge_alias.md。"""
from __future__ import annotations
from dataclasses import dataclass
from itertools import product
from random import Random
from full import weak_y as wy
from full.normal_y import normalize
from low.native_bt import bt_step,show_bt
from full.embedding import bt_standard
from .ridge_port import _fire,_one
from .ledge import pair as bracket
from .ledge_port import H,F
from .ledge_words import plug
from .cnf_upper import K,I

def high_source(c,d):
    a=wy.bad_root(c)
    if a>=0 and c[a]==H(a,d):
        return a
    return None

def profile(y,d):
    T=wy.encode(y,check=False)
    froms={}
    using={}
    for i,c in enumerate(T):
        for j,h in enumerate(c):
            if h and h[0][2]>d:
                assert h==H(j,d) and high_source(c,d)==j and all(not b for b in c[j+1:])
                froms[i]=j
                using.setdefault(j,[]).append(i)
    for i,s in froms.items():
        assert i not in using
    return T,froms,using

def live(s,j,T,using):
    return any(i==j or (i<j and T[j][i])for i in using.get(s,()))

@dataclass(frozen=True)
class Unit:
    x:int
    y:int
    z:int|None=None

    def shift(self,c,n):
        def mv(i):
            return i+n if i is not None and i>=c else i
        return Unit(mv(self.x),mv(self.y),mv(self.z))

    def choose(self,hot):
        return self.y if hot else self.x

def _represented(h,slots,d,p):
    g=H(p,d) if p is not None else ()
    for i,e in wy.pairs(h):
        g=wy.extend(g,slots[i],min(e,d))
    return g

@dataclass(frozen=True)
class Packet:
    d:int
    y:tuple
    A:tuple
    items:tuple
    spare:int|None=None
    p:int|None=4
    q:int=5

    @classmethod
    def start(cls,d,y,*,inside_v=False):
        tab,g,users=profile(y,d)
        if inside_v:
            A=wy._unpack(wy.step(raw(d),len(y)+2,check=False),False)[0]
            r=tuple(Unit(5+2*i,5+2*i,6+2*i if i in users else None)
                    for i in range(len(y)))
            return cls(d,y,A,r,p=None,q=3)
        top=bracket(d)[0]
        A=wy._unpack(_one(top,len(y)+1),True)[0]
        r=tuple(Unit(7+2*i,7+2*i,8+2*i if i in users else None)
                 for i,c in enumerate(tab))
        return cls(d,y,A,r)

    def F(self,x):
        return wy.extend((),x,self.d) if self.p is None else F(self.p,x,self.d)

    def H(self,x):
        return H(x if self.p is None else self.p,self.d)

    def validate(self):
        T,owners,users=profile(self.y,self.d)
        p,q,A,d=self.p,self.q,self.A,self.d
        assert len(self.items)==len(T)
        end=q+1
        for j,row in enumerate(self.items):
            x,y,z=row.x,row.y,row.z
            assert end<x<=y
            if x<y:
                assert A[y][x]>=self.F(x)
            for i in (x,y):
                assert (p is None or A[i][p]>=H(p,d)) and A[i][q]>=self.F(q)
            if z is not None:
                assert z>y and A[z][y]>=self.H(y)
                end=z
            else:
                assert j not in users
                end=y
            for i,h in enumerate(T[j]):
                if not h:continue
                used=set([i]+[a for a,e in wy.pairs(h)])
                choices=[(s.x,s.y)if k in used and s.x<s.y and live(k,j,T,users)
                         else (s.x,)for k,s in enumerate(self.items[:j])]
                for slots in product(*choices):
                    target=_represented(h,slots,d,p)
                    for r in (x,y):
                        assert A[r][slots[i]]>=target,(self.y,j,i,h,self.items,r,slots[i],A[r][slots[i]],target)
        if self.spare is not None:
            assert end<self.spare and A[self.spare][q]>=self.F(q)
        return self

    def branch(self,n):
        d,p=self.d,self.p
        T,owners,users=profile(self.y,d)
        x=len(T)-1
        a=wy.bad_root(T[-1])
        t=wy.step(self.y,n,check=False)
        if n==0 or a<0:
            return Packet(d,t,self.A,self.items[:-1],self.items[-1].x,p,self.q).validate()
        active=live(a,x,T,users)
        high=(x in owners)
        assert not high or active
        out=list(self.items[:a])
        body=self.items[a:]
        A=self.A
        for _ in range(n):
            old=self.items[:a]+body
            b=body[0]
            C=b.choose(active)
            U=body[-1].x
            slots=tuple(z.choose(live(i,x,T,users))for i,z in enumerate(old))
            h=_represented(T[-1][a],slots,d,p)
            assert A[U][C]>=h
            A=_fire(A,C,U,h)
            left=body[:-1]
            new=tuple(v.shift(C,U-C)for v in body)
            if C>b.x:
                w=new[0]
                new=(Unit(w.y,w.y,w.z),)+new[1:]
            if high and C==b.x:
                assert C==b.y and b.z is not None
                A=_fire(A,C,b.z,self.H(C))
                left=tuple(v.shift(C,b.z-C)for v in left)
                left=(Unit(C,left[0].y,left[0].z),)+left[1:]
                new=tuple(v.shift(C,b.z-C)for v in new)
            out.extend(left)
            body=new
        out.extend(body[:-1])
        return Packet(d,t,A,tuple(out),body[-1].x,p,self.q).validate()

def raw(d):
    a=d+3
    return (1,2,a+2,2*a+2)

def target(d):
    return ((),((0,K(1,1)*d+I(1)*2),))

def check_once(y,d,n):
    return Packet.start(d,y).validate().branch(n)


if __name__=='__main__':
    for d in (1,2):
        for i in range(4):
            y=wy.step(raw(d),i,check=False)
            p=check_once(y,d,2)
            print(y,p.y,len(p.A))

def trim(p,n):
    return Packet(p.d,p.y[:n],p.A,p.items[:n],p=p.p,q=p.q).validate()

def test(depth=2,reps=150,seed=123453,*,inside_v=False):
    rng=Random(seed)
    cnt=top=dual=0
    for d in range(1,depth+1):
        for j in range(reps):
            z=wy.step(raw(d),rng.randint(1,4),check=False)
            if j%3==0:z=z[:-1]+(d+6,)
            else:z=z[:-1]+(rng.randint(1,z[-1]),)
            p=Packet.start(d,z,inside_v=inside_v).validate()
            for _ in range(12):
                if len(p.A)>78 or not p.y:break
                n=rng.choice((0,1,1,1,2))
                if high_source(wy.encode(p.y,check=False)[-1],d)is not None and n:top+=1
                if any(z.y>z.x for z in p.items):dual+=1
                p=p.branch(n)
                cnt+=1
                if len(p.y)>=4 and rng.random()<.46:p=trim(p,rng.randint(2,len(p.y)-1))
    print('次数范围',depth,'分支',cnt,'高切',top,'带双代表',dual)
