"""正首幂的原生上界有限核验。测试只取低段内的弱参数。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from low.native_bt import _copy,reachable
from low.bridge import to_BT
from .direct_power import *
from .direct_words import dm,Lane,child


@lru_cache(maxsize=8192)
def exponents(u):
    if not oy.is_thin(u):raise ValueError
    return tuple(to_BT(oy.log_omega(a))for a in oy.components(u))


def lift(b):
    return ((),)+tuple(c or ((0,()),)for c in _copy(b,0,1))


def digit(cols,p,d):
    a=list(cols[:p+1]);child(a,p,d)
    return wy.decode(tuple(a))[-1]


@dataclass(frozen=True)
class Unit:
    x:int
    b:int
    lane:tuple
    t:tuple
    def shift(self,a,j):return Unit(self.x+a,self.b+j,self.lane,self.t)
    @property
    def base(self):return self.lane[:-1]if self.lane and not self.lane[-1]else self.lane
    def price(self,h):return Lane(self.lane[:-1],self.lane[-1]).price(h)


@dataclass(frozen=True)
class State:
    W:tuple
    y:tuple
    b:tuple
    units:tuple

    def price(self,h):
        if not h:return ()
        by={u.x:u for u in self.units}
        v=by[h[0][1]].price(h)
        return tuple((k,by[q].b if k%2 else q)for k,q in v)

    def end(self,u):
        return u.b+len(insert(u.b,self.W,exponents(u.t),u.b+1))

    def check(self):
        assert self.y and self.y[0]==1
        assert bt_standard(self.b)
        Z=lift(self.b)
        t=wy.encode(self.y,check=False)
        assert len(Z)==self.end(self.units[-1])+1
        px=0;pb=0
        by={}
        slots={}
        for j,u in enumerate(self.units):
            x,p=u.x,u.b
            assert x==px and p>=pb
            by[x]=u
            c=t[x]
            assert not j or c[0]==wy.extend((),0,0)
            slots[p]=dm._column(Z[p],p,0)
            assert all(q in slots for q,h in Z[p])
            for i,h in enumerate(c):
                if not h:continue
                assert i in by
                if h[0][1]==i:
                    v=by[i].lane
                    assert v[-1]>=h[0][2]
                    assert v<u.lane or v==u.lane and h[0][2]<v[-1]
                price=self.price(h)
                assert price<=cn.word(u.base)
                g=p
                while g>by[i].b:
                    g=next((q for v,q in slots[g]if v>=price),-1)
                assert g==by[i].b
            px=x+1+len(u.t);pb=self.end(u)+1
            if u.t:
                h=digit(t,x,self.W[-1])
                assert self.y[x+1:px]==tuple(k+h-1 for k in u.t)
            assert Z[p+1:pb]==insert(p,self.W,exponents(u.t),p+1)
        assert px==len(self.y)
        return self

    @classmethod
    def start(cls,W,t):
        return cls(W,ypower(W,t),bpower(W,exponents(t)),(Unit(0,0,(0,),()),Unit(1,1,(0,0),t)))

    def step(self,n,*,initial=False):
        y=wy.step(self.y,n,check=False)
        u=self.units[-1]
        if u.t and u.t[-1]>1:
            s=wy.step(u.t,n,check=False)
            if initial:
                if not s:return None
                result=State.start(self.W,s)
            else:
                root=u.b-1
                b=self.b[:u.b]+insert(root,self.W,exponents(s),u.b)
                unit=Unit(u.x,u.b,u.lane,s)
                result=State(self.W,y,b,self.units[:-1]+(unit,))
            assert result.y==y and reachable(self.b,result.b)
            return result if initial else result.check()
        if u.t:
            W=self.W;A=W[:-1];j=W[-1]
            extra=len(u.lane)+1
            if j:
                d=j-1
                src=bt_step(self.b,extra+n+int(bool(A)))
                cap=src[:-1]+(src[-1][:-1]+((u.b-1,()),),)
                assert reachable(src,cap)
                def lane(k):return A+(d,)*(extra+k+1)
            else:
                cap=self.b
                def lane(k):return W
            S=u.t[:-1]
            by=1+len(S);bb=1+len(insert(u.b,W,exponents(S),u.b+1))
            c=len(A)if initial else 0
            b=bt_step(cap,n+c)
            units=list(self.units[:-1])
            for k in range(c):units.append(Unit(u.x+k,u.b+k*bb,A[:k+1],()))
            for k in range(n+1):
                units.append(Unit(u.x+c+k*by,u.b+(c+k)*bb,lane(k),S))
            assert b<self.b
            return State(W,y,b,tuple(units)).check()
        if len(self.units)<=1 or self.y[-1]==2:
            if u.x:assert self.y[-1]==2
            return None
        if n==0:
            units=self.units[:-1]
            b=self.b[:self.end(units[-1])]
        else:
            t,seam,p=wy.cut(self.y,check=False)
            assert p>0
            j=next(j for j,x in enumerate(self.units)if x.x==p)
            r=self.units[j].b
            pay=max(self.price(h) for h in seam[p:])
            pay=tuple((d,i-1 if d%2 else i)for d,i in pay)
            cap=dm._ordinary(self.b,r-1,pay,0,True)
            b=bt_step(cap,n)
            units=self.units[:-1]+tuple(old.shift(k*(u.x-p),k*(u.b-r))
                  for k in range(1,n+1)for old in self.units[j:-1])
            b=b[:self.end(units[-1])]
        assert b<self.b
        return State(self.W,y,b,units).check()
