"""跨父以后仍保留弱关联的多组共用根。"""
from __future__ import annotations
from dataclasses import dataclass
from collections import Counter
from random import Random
from .direct_power_cover import lift
from .direct_back import Back,one,lower,Interior
from .direct_words import *


@dataclass(frozen=True)
class Unit:
    y:int
    b:int
    v:tuple
    rows:tuple
    stem:bool=False
    mark:bool=False
    def shifted(self,y,b):
        return Unit(self.y+y,self.b+b,self.v,self.rows,self.stem,self.mark)
    @property
    def base(self):return self.v[:-1]if self.v and (self.stem or not self.v[-1])else self.v
    def price(self,h):return Lane(self.v[:-1],self.v[-1]).price(h)
    def bt(self):
        r=[() for _ in range(self.b+1)]
        output(r,self.b,self.rows)
        return tuple(r[self.b+1:])
    def bend(self):return self.b+1+width(self.rows)
    def part(self,y):
        cols=list(wy.encode(y[:self.y+1],check=False))
        emit(cols,self.y,self.base,self.rows)
        return wy.decode(tuple(cols),check=False)[self.y+1:]


@dataclass(frozen=True)
class State:
    y:tuple
    b:tuple
    units:tuple
    sw:Interior

    @classmethod
    def begin(cls,back,n):
        back.check();sw=back.core
        rows=sw.tree.rows
        c=sw.s
        path=[Unit(0,0,(0,),())]
        p=Unit(1,1,(0,0),rows)
        for _,S in sw.path:
            H=p.rows[:-1]
            W,F=p.rows[-1]
            k=fissure(p.base,W)
            x=p.y;B=p.b
            for i in range(k,len(W)):
                v=W[:i+1]
                if i+1<len(W):
                    a=tuple(r for r in H if r[0][:i+1]>v)
                else:a=H
                q=Unit(x,B,v,a,True)
                path.append(q)
                x=x+1+len(q.part(c))
            p=Unit(x,q.bend(),W+(0,),F)
        path.append(p)
        assert path[-1].b==sw.x+1 and path[-1].y==sw.q
        if not F and W[-1]:
            d=W[-1]-1
            parent=path[-2]
            h=max(len(u.v)for u in path)+2
            path[-2]=Unit(parent.y,parent.b,W[:-1]+(d,)*h,parent.rows)
            path[-1]=Unit(p.y,p.b,p.v,p.rows,mark=True)
        cut=next(i for i,z in enumerate(path)if z.b==back.parent+1 and z.y==back.y_parent)
        if n:
            wY=len(c)-back.y_parent
            wB=len(sw.tree.bt())-back.parent
            path=path[:cut]+[z.shifted(i*wY,i*wB)for i in range(n+1)for z in path[cut:]]
        return cls(wy.step(back.y(raw=True),n,check=False),bt_step(back.bt(),n),tuple(path),sw).check()

    def alias(self):
        U=self.units
        if len(U)<2:return 0
        c=wy.encode(self.y,check=False)[U[-1].y]
        return max((i for i in range(1,len(U)-1)if U[i].b==U[i-1].b and c[U[i].y]>=one(U[i].y)),default=0)

    def floor(self,a):return cn.word(self.units[a-1].v)if a else ()
    def price(self,h,a):
        if not h:return ()
        if h==one(0):return cn.word((0,))
        if h[0][1]<self.units[a].y:return self.floor(a)
        by={u.y:u for u in self.units}
        val=by[h[0][1]].price(h)
        return tuple((k,by[q].b if k%2 else q)for k,q in val)

    def check(self):
        y,b,U,sw=self.y,lift(self.b),self.units,self.sw
        assert bt_standard(self.b)
        t=wy.encode(y,check=False)
        idx={};pts={};a=0;nx=0;aliases=[]
        for j,u in enumerate(U):
            x,z,V,S=u.y,u.b,u.v,u.rows
            assert x==nx
            assert valid(S,u.base)
            assert all(v>V or v==V and (f or not v[-1])for v,f in S)
            c=t[x]
            same=j and z==U[j-1].b
            if same:
                last=U[j-1]
                assert S[:len(last.rows)]==last.rows and V>last.v
                assert c[last.y]==wy.extend((),last.y,last.v[-1])
                aliases.append(j);a=j
            elif j:
                assert z>=U[j-1].bend()
                a=0
                for k in aliases:
                    r=U[k].y;h=U[k-1].y
                    if c[r]>=one(r):a=k
                    else:
                        assert c[r]==c[h] and c[r] in ((),one(0)),(r,h,c[r],c[h],x)
                        if c[r]:assert any(t[v.y][r]>=one(r)and c[v.y] and v.b>U[k].b for v in U[k+1:j]),(x,r,h,"bridge")

            waiting=[z]
            while waiting:
                k=waiting.pop()
                if k in pts:continue
                pts[k]=dm._column(b[k],k,0)
                waiting.extend(i for i,h in b[k])
            if u.mark:
                W=sw.path[-1][1][-1][0]
                r=wy.bad_root(c)
                assert c==t[r]+(one(r,W[-1]),)+((),)*(x-r-1)
                assert b[z]==terminal(W,idx[r].b,z)
                for k in idx:
                    if k<=r:continue
                    inside=t[k][r]
                    assert inside in ((),one(0))or idx[k].mark and inside==one(r,W[-1]),(x,r,k,inside)
            for i,h in enumerate(c):
                if not h:continue
                root,d=h[0][1:]
                if idx[i].mark:
                    assert h==one(0)and c[wy.bad_root(t[i])]==one(0),(x,i,h)
                if u.mark and i==r:continue
                if i==root:
                    m=idx[i].v
                    assert m and m[-1]>=d
                    assert m<V or m==V and d<m[-1],(m,V,x,i)
                if same or i<U[a].y:continue
                val=self.price(h,a)
                p=z
                while p>idx[i].b:p=next((j for v,j in pts[p]if val<=v),-1)
                assert p==idx[i].b,(i,x,z,h,val,p)
            part=u.part(y)
            assert b[z+1:u.bend()]==u.bt()
            assert y[x+1:x+1+len(part)]==part,(u,part,y)
            nx=x+1+len(part)
            idx[x]=u
        assert nx==len(y) and U[-1].bend()==len(b)
        assert len(U)==1 or U[-1].b>U[-2].b
        return self

    def reveal(self):
        v=self;sw=self.sw
        while v.units[-1].rows:
            q=v.units[-1]
            W,F=q.rows[-1]
            if not F:break
            H=q.rows[:-1]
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
                    p=Unit(x,q.b,V,H,True)
                    path.append(p)
                    x=x+1+len(p.part(v.y))
            path.append(Unit(x,p.bend(),W+(0,),F))
            v=State(v.y,v.b,tuple(path),sw).check()
        return v

    def opening(self,n):
        sw=self.sw;q=self.units[-1];B=q.b
        y=wy.step(self.y,n,check=False)
        W,F=q.rows[-1]
        assert not F
        k=fissure(q.base,W)
        H=q.rows[:-1]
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
        wB=len(self.b)-B
        path=list(self.units[:-1])+[p.shifted(0,i*wB)for i,p in enumerate(path[len(self.units)-1:])]
        for l in range(n+1):
            path.append(Unit(x+l*wY,B+(m+l)*wB,lane(l),H))
        b=bt_step(cap,n+m)
        return State(y,b,tuple(path),sw).check()

    def terminal(self,n):
        U=self.units
        q=U[-1]
        W=self.sw.path[-1][1][-1][0]
        A=W[:-1];d=W[-1]-1
        y=wy.step(self.y,n,check=False)
        h=max(len(v.v)for v in U)+2
        r=wy.cut(self.y,check=False)[-1]
        cut=next(i for i,v in enumerate(U)if v.y==r)
        a=U[cut]
        release=not n and cut==self.alias()and cut==len(U)-2
        src=bt_step(self.b,1 if release else h+n+int(bool(A)))
        cap=src[:-1]+(src[-1][:-1]+((a.b-1,()),),)
        assert reachable(src,cap)
        path=list(U[:cut])
        for k in range(n+1):
            s=Unit(a.y,a.b,A+(d,)*(h+k+1),a.rows)
            path.extend(v.shifted(k*(q.y-r),(k+int(release))*(q.b-a.b))for v in (s,)+U[cut+1:-1])
        b=bt_step(cap,n+int(release))[:path[-1].bend()-1]
        return State(y,b,tuple(path),self.sw).check()

    def step(self,n):
        sw=self.sw
        u=self.reveal()
        U=u.units
        p=U[-1]
        if p.rows:return u.opening(n)
        if p.mark:
            return u.terminal(n)
        if u.y[-1]<=2:return None
        y=wy.step(u.y,n,check=False)
        a=u.alias()
        if not n and (not a or a!=len(U)-2):
            path=U[:-1]
            b=u.b[:path[-1].bend()-1]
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
            b=bt_step(cap,n+int(release))[:path[-1].bend()-1]
        assert b<u.b
        return State(y,b,path,sw).check()


def test(size=800,d=2,m=6,steps=15,seed0=814,marks=0):
    from .direct_interior_checks import inputs,nodes
    rng=Random(seed0);st=Counter()
    for a in inputs(rng,size,d,m):
        b=a.bt()
        for x in list(nodes(a.rows))[1:]:
            base=lower(b+(((x,()),(0,())),),True)
            if not base:continue
            w,f=base.path[-1][1][-1]
            if bool(not f and w[-1])!=bool(marks):continue
            for p,r in base.path[:-1]:
                back=Back(base,p)
                n=rng.randint(1,3)
                plan=[n]
                v=None
                try:
                    v=State.begin(back,n)
                    st["width"]=max(st["width"],len(v.y))
                    for _ in range(steps):
                        if len(v.y)>54 or len(v.b)>82 or max(v.y)>4500000:break
                        k=rng.choice((0,0,1,1,2))
                        if len(v.y)>20:k=min(k,1)
                        plan.append(k)
                        if v.units[-1].mark:st["heat"]+=1
                        t=v.step(k)
                        if t is None:break
                        assert t.b<v.b
                        if v.alias():st["shared"]+=1
                        st["steps"]+=1
                        v=t
                except Exception:
                    print('fail',a,x,p,plan,flush=True)
                    if v:print(v.y,show_bt(v.b),v.units,flush=True)
                    raise
                st['cases']+=1
    print(dict(st),flush=True)


if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))
