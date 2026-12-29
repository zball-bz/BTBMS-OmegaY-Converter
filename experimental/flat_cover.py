"""独立次数表的强覆盖。一个显点的待开私段可以跨越任意多活动根。"""
from __future__ import annotations
from dataclasses import dataclass
from .flat_words import *
from . import cnf_upper as cn,dormant as dm
from low.native_bt import _word


@dataclass(frozen=True)
class Unit:
    y:int
    b:int
    v:tuple
    rows:tuple
    def shifted(self,y,b):
        return Unit(self.y+y,self.b+b,self.v,self.rows)
    @property
    def bend(self):return self.b+1+len(self.rows)
    @property
    def base(self):return self.v[:-1] if self.v and not self.v[-1] else self.v
    def price(self,h):
        assert self.v
        return Lane(self.v[:-1],self.v[-1]).price(h)


@dataclass(frozen=True)
class State:
    y:tuple
    b:tuple
    units:tuple

    @classmethod
    def start(cls,z):
        return cls(z.y(),z.bt(),(Unit(0,0,(),z.rows),)).check()

    def price(self,h):
        if not h:return ()
        by={u.y:u for u in self.units}
        val=by[h[0][1]].price(h)
        return tuple((k,by[x].b if k%2 else x)for k,x in val)

    def check(self):
        y,b,U=self.y,self.b,self.units
        assert bool(y)==bool(b)==bool(U)
        if not y:return self
        assert len(b)==U[-1].bend and bt_standard(b)
        cols=wy.encode(y)
        pts=tuple(dm._column(c,i,0)for i,c in enumerate(b))
        idx={}
        predicted=[]
        old=0
        for u in U:
            x,z,V,S=u.y,u.b,u.v,u.rows
            assert x==len(predicted)and old<=z
            old=u.bend
            assert all(w>u.base for w in S)
            c=cols[x]
            values={}
            for i,h in enumerate(c):
                if not h:continue
                root,d=h[0][1:]
                if i==root:
                    a=idx[i].v
                    assert a and a[-1]>=d
                    assert a<V or a==V and d<a[-1],(a,V,i,x,d,self)
                fee=self.price(h)
                values[h]=fee
                p=z
                while p>idx[i].b:
                    p=next((j for v,j in pts[p] if fee<=v),-1)
                assert p==idx[i].b,(i,x,z,h,fee,p,self)
            seq=[values[h] for h in sorted(values)]
            assert all(a<b for a,b in zip(seq,seq[1:]))
            assert all(a<=cn.word(u.base)for a in seq)
            predicted.append(c)
            emit(predicted,x,u.base,S)
            for j,w in enumerate(S,z+1):
                assert b[j]==terminal(w,z,j)
            idx[x]=u
        assert tuple(predicted)==cols
        return self

    def opening(self,n):
        q=self.units[-1]
        y=wy.step(self.y,n)
        W=q.rows[-1]
        k=fissure(q.base,W)
        earlier=q.rows[:-1]
        bwidth=len(q.rows)
        units=list(self.units[:-1])
        x=q.y;B=q.b
        cols=list(wy.encode(self.y[:x+1]))
        for i in range(k,len(W)-1):
            V=W[:i+1]
            A=tuple(w for w in earlier if w[:i+1]>V)
            units.append(Unit(x,B,V,A))
            emit(cols,x,V,A)
            x=child(cols,x,W[i])
            B+=bwidth
        _,_,t=wy.cut(self.y)
        assert t==x,(x,t,W,k,q,self)
        ywidth=len(self.y)-1-x
        A=W[:-1];j=W[-1]
        if j:
            d=j-1
            extra=len(q.v)+1
            src=bt_step(self.b,extra+n+int(bool(A)))
            cap=src[:-1]+(src[-1][:-1]+((q.b,()),),)
            assert reachable(src,cap)
            def lane(l):return A+(d,)*(extra+l+1)
        else:
            cap=self.b
            def lane(l):return A+(0,)
        b=bt_step(cap,n+len(A)-k)
        for l in range(n+1):
            units.append(Unit(x+l*ywidth,B+l*bwidth,lane(l),earlier))
        t=State(y,b,tuple(units))
        assert t.b<self.b
        return t.check()

    def step(self,n):
        U=self.units
        q=U[-1]
        if q.rows:return self.opening(n)
        v=wy.step(self.y,n)
        if not n or self.y[-1]==1:
            units=U[:-1]
            b=self.b[:units[-1].bend] if units else ()
        else:
            _,seam,p=wy.cut(self.y)
            idx=next(i for i,u in enumerate(U)if u.y==p)
            z=U[idx].b
            dY=q.y-p;dB=q.b-z
            pay=max(self.price(h)for h in seam[p:])
            cap=dm._ordinary(self.b,z,pay,0,True)
            units=U[:-1]+tuple(u.shifted(j*dY,j*dB)for j in range(1,n+1)for u in U[idx:-1])
            b=bt_step(cap,n)[:units[-1].bend]
        assert b<self.b
        return State(v,b,units).check()
