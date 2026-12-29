"""给正首直接树末个根块加幂次时的逐支核验。"""
from __future__ import annotations
from dataclasses import dataclass
from collections import Counter
from random import Random
from low.native_bt import _copy
from .direct_power_cover import lift,exponents
from .direct_switch_checks import switches,PARAM
from .direct_switch import Switch
from .direct_words import *


@dataclass(frozen=True)
class Unit:
    y:int
    b:int
    v:tuple
    rows:tuple
    stem:bool=False
    weight:tuple=()
    depth:int=0
    def shifted(self,y,b):
        return Unit(self.y+y,self.b+b,self.v,self.rows,self.stem,self.weight,self.depth)
    @property
    def base(self):return self.v[:-1]if self.v and (self.stem or not self.v[-1])else self.v
    def price(self,h):return Lane(self.v[:-1],self.v[-1]).price(h)
    def segments(self,switch):
        return getattr(switch,"path",((switch.x,switch.tree.rows),))
    def chip(self,switch):
        if not self.weight:return None
        r=self.segments(switch)[self.depth][1]
        assert self.rows==r[:-1]
        return r[-1]
    def full(self,switch):
        if not self.weight:return self.rows
        return self.rows+(self.chip(switch),)
    def after(self,switch):
        if self.weight:
            assert self.weight[-1]==1
            if self.depth+1<len(self.segments(switch)):return self.rows,()
            return self.rows,self.weight[:-1]
        return self.rows[:-1],()
    def bt(self,switch):
        r=[() for _ in range(self.b+1)]
        output(r,self.b,self.rows)
        if self.weight:
            w,f=self.chip(switch)
            x=self.segments(switch)[self.depth][0]
            left=len(r)+switch.x-x
            output(r,self.b,((w,f),))
            block=tuple(r[left:]);del r[left:]
            for v in exponents(self.weight):
                p=len(r)
                r.extend(_copy(block,left,p-left))
                r.extend(a or ((p,()),)for a in _copy(v,0,len(r)))
        return tuple(r[self.b+1:])
    def bend(self,switch):return self.b+1+len(self.bt(switch))
    def part(self,switch,y):
        cols=list(wy.encode(y[:self.y+1],check=False))
        emit(cols,self.y,self.base,self.full(switch))
        z=wy.decode(tuple(cols),check=False)
        if self.weight:
            w,f=self.segments(switch)[-1][1][-1]
            a=[()]
            emit(a,0,w,f)
            n=len(a)
            ins=z[-n:]
            t=list(z[:-n])
            for k in self.weight:
                if k==1:t.extend(ins)
                else:t.append(k+ins[0]-1)
            z=tuple(t)
        return z[self.y+1:]


@dataclass(frozen=True)
class State:
    y:tuple
    b:tuple
    units:tuple
    sw:Switch

    @classmethod
    def start(cls,sw,t):
        y=sw.yp(t)
        b=sw.bp(exponents(t))
        first=Unit(0,0,(0,),())
        second=Unit(1,1,(0,0),sw.tree.rows[:-1],False,t)
        return cls(y,b,(first,second),sw).check()

    def alias(self):
        U=self.units
        return max((i for i in range(1,len(U))if U[i].b==U[i-1].b),default=0)
    def floor(self,a):return cn.word(self.units[a-1].v)if a else ()
    def price(self,h,a):
        if not h:return ()
        if h[0][1]<self.units[a].y:return self.floor(a)
        by={u.y:u for u in self.units}
        val=by[h[0][1]].price(h)
        return tuple((k,by[q].b if k%2 else q)for k,q in val)

    def check(self):
        y,b,U,sw=self.y,lift(self.b),self.units,self.sw
        assert bt_standard(self.b)
        t=wy.encode(y,check=False)
        idx={};pts={};a=0;nx=0
        for j,u in enumerate(U):
            x,z,V,S=u.y,u.b,u.v,u.full(sw)
            assert x==nx
            assert valid(S,u.base)
            assert all(v>V or v==V and (f or not v[-1])for v,f in S)
            c=t[x]
            same=j and z==U[j-1].b
            if same:
                last=U[j-1]
                assert S[:len(last.rows)]==last.rows and V>last.v
                assert c[last.y]==wy.extend((),last.y,last.v[-1])
                a=j
            elif j:
                assert z>=U[j-1].bend(sw)
                if a:assert c[U[a].y]>=wy.extend((),U[a].y,0)
            waiting=[z]
            while waiting:
                k=waiting.pop()
                if k in pts:continue
                pts[k]=dm._column(b[k],k,0)
                waiting.extend(i for i,h in b[k])
            for i,h in enumerate(c):
                if not h:continue
                root,d=h[0][1:]
                if i==root:
                    m=idx[i].v
                    assert m and m[-1]>=d
                    assert m<V or m==V and d<m[-1],(m,V,x,i)
                if same or i<U[a].y:continue
                val=self.price(h,a)
                p=z
                while p>idx[i].b:p=next((j for v,j in pts[p]if val<=v),-1)
                assert p==idx[i].b,(i,x,z,h,val,p)
            part=u.part(sw,y)
            assert b[z+1:u.bend(sw)]==u.bt(sw)
            assert y[x+1:x+1+len(part)]==part,(u,part,y)
            nx=x+1+len(part)
            idx[x]=u
        assert nx==len(y) and U[-1].bend(sw)==len(b)
        assert self.alias()<len(U)-1 or len(U)==1
        return self

    def reveal(self):
        v=self;sw=self.sw
        while v.units[-1].full(sw):
            q=v.units[-1]
            W,F=q.full(sw)[-1]
            if not F or q.weight and q.weight[-1]>1:break
            H,t=q.after(sw)
            k=fissure(q.base,W)
            path=list(v.units[:-1])
            cols=list(wy.encode(v.y[:q.y+1],check=False))
            x=q.y
            for i in range(k,len(W)):
                V=W[:i+1]
                if i+1<len(W):
                    a=tuple(r for r in H if r[0][:i+1]>V)
                    path.append(Unit(x,q.b,V,a,True))
                    emit(cols,x,V[:-1],a)
                    x=child(cols,x,W[i])
                else:
                    p=Unit(x,q.b,V,H,True,t,q.depth)
                    path.append(p)
                    x=x+1+len(p.part(sw,v.y))
            if q.weight and q.depth+1<len(q.segments(sw)):
                path.append(Unit(x,p.bend(sw),W+(0,),F[:-1],False,q.weight,q.depth+1))
            else:path.append(Unit(x,p.bend(sw),W+(0,),F))
            v=State(v.y,v.b,tuple(path),sw).check()
        return v

    def opening(self,n):
        sw=self.sw;q=self.units[-1];B=q.b
        y=wy.step(self.y,n,check=False)
        if q.weight and q.weight[-1]>1:
            t=wy.step(q.weight,n,check=False)
            p=Unit(q.y,B,q.v,q.rows,q.stem,t,q.depth)
            b=self.b[:B]+_copy(p.bt(sw),0,-1)
            assert reachable(self.b,b)
            return State(y,b,self.units[:-1]+(p,),sw).check()
        W,F=q.full(sw)[-1]
        assert not F
        k=fissure(q.base,W)
        H,t=q.after(sw)
        path=list(self.units[:-1])
        x=q.y
        cols=list(wy.encode(self.y[:x+1],check=False))
        for i in range(k,len(W)-1):
            V=W[:i+1]
            a=tuple(r for r in H if r[0][:i+1]>V)
            path.append(Unit(x,B,V,a))
            emit(cols,x,V,a)
            x=child(cols,x,W[i])
        assert wy.cut(self.y,check=False)[-1]==x
        A=W[:-1];j=W[-1]
        if j:
            d=j-1
            extra=len(q.v)+1
            src=bt_step(self.b,extra+n+int(bool(A)))
            cap=src[:-1]+(src[-1][:-1]+((B-1,()),),)
            assert reachable(src,cap)
            def lane(l):return A+(d,)*(extra+l+1)
        else:
            cap=self.b
            def lane(l):return W
        m=len(A)-k
        wY=len(self.y)-1-x
        wB=len(self.b)+1-1-B
        path=list(self.units[:-1])+[p.shifted(0,i*wB)for i,p in enumerate(path[len(self.units)-1:])]
        for l in range(n+1):
            path.append(Unit(x+l*wY,B+(m+l)*wB,lane(l),H,False,t,q.depth))
        b=bt_step(cap,n+m)
        return State(y,b,tuple(path),sw).check()

    def step(self,n):
        sw=self.sw
        u=self.reveal()
        U=u.units
        p=U[-1]
        if p.full(sw):return u.opening(n)
        if u.y[-1]<=2:return None
        y=wy.step(u.y,n,check=False)
        a=u.alias()
        if not n and (not a or a!=len(U)-2):
            path=U[:-1]
            b=u.b[:path[-1].bend(sw)-1]
        else:
            _,seam,r=wy.cut(u.y,check=False)
            idx=next(i for i,v in enumerate(U)if v.y==r)
            assert idx>0 and idx>=a
            z=U[idx].b
            price=max(u.floor(a),*(u.price(h,a)for h in seam[r:]))
            release=bool(a and idx==a and (n==0 or price==u.floor(a)))
            if not n:
                assert release
                price=u.floor(a)
            pay=tuple((d,x-1 if d%2 else x)for d,x in price)
            cap=dm._ordinary(u.b,z-1,pay,0,True)
            path=U[:idx]+tuple(v.shifted(j*(p.y-r),(j+int(release))*(p.b-z))
                       for j in range(n+1)for v in U[idx:-1])
            b=bt_step(cap,n+int(release))[:path[-1].bend(sw)-1]
        assert b<u.b
        return State(y,b,path,sw).check()


def test(n=2000,d=2,rounds=20,seed=5795):
    rng=Random(seed);st=Counter()
    for sw in switches(rng,n,d,4):
        if not sw.strict:continue
        t=rng.choice(PARAM)
        b=sw.bp(exponents(t),check=False)
        if not bt_standard(b):continue
        v=State.start(sw,t)
        plan=[]
        for _ in range(rounds):
            if len(v.y)>48 or len(v.b)>80 or max(v.y)>2**22:break
            j=rng.choice((0,0,1,1,2))
            if len(v.y)>22:j=min(j,1)
            plan.append(j)
            try:
                t0=v.reveal()
                u=t0.step(j)
            except Exception:
                print(sw,t,plan,v,flush=True);raise
            if u is None:break
            assert u.b<v.b and wy.step(v.y,j,check=False)==u.y
            st["moves"]+=1
            st["alias"]+=int(bool(t0.alias()))
            st["release"]+=int(u.alias()<t0.alias())
            if t0.units[-1].weight:st["power"]+=1
            v=u
        st["cases"]+=1
    print(dict(st))


if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))
