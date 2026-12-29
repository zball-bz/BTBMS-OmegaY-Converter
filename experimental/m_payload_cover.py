"""开放层和最内不透明材料同时运作的检查。序号仅是有限路径上的保序编号。"""
from dataclasses import dataclass
from collections import Counter
from random import Random
from full import weak_y as w, ordinal_y as ar, grades as bt
from full.embedding import bt_standard
from full.normal_y import normalize
from low.native_bt import reachable
from experimental import pure_cover as tail
from experimental import m_open as op
if __package__:
    from .m_multi import fee,Cover
    from .m_payload import Frame
else:
    from m_multi import fee,Cover
    from m_payload import Frame
bare=bt.BARE


@dataclass
class State:
    a:Frame
    y:tuple
    levels:tuple
    bags:dict

    @classmethod
    def source(cls,a,mats):
        s=len(a.P)+1+a.copies
        l=(0,)*s+tuple(i for i in reversed(range(1,a.number+1))for j in range(3))
        y=a.raw(((),)*len(mats))
        return cls(a,y,l+(0,)*(2*len(mats)),{len(l)+1+2*i:t for i,t in enumerate(mats)})

    def __post_init__(self):
        self.S=tail.Y(self.y,self.a.d,self.a.copies,self.a.P)
        assert len(self.levels)==len(self.y)
        assert {g for g in self.S.marks if not self.levels[g]}==self.bags.keys()
        for q,gs in self.S.owners.items():
            if not self.levels[q]:
                vals=[normalize(self.bags[g])for g in gs]
                assert vals==sorted(vals,reverse=True)

    def price_root(self,g):
        return 2*self.y[g]-self.y[self.S.marks[g]]-(self.a.copies+1)*self.a.d

    def real(self):
        out=[]
        for i,h in enumerate(self.y):
            out.append(h)
            if i in self.bags:
                cost=self.price_root(i)
                out.extend(j+cost-1 for j in self.bags[i])
        return tuple(out)

    def move(self,n):
        x=len(self.y)-1
        t=self.bags.get(x)
        prices=self.bags.copy()
        if t and (not n or t[-1]!=1):
            prices[x]=w.step(t,n,check=False)
            z=State(self.a,self.y,self.levels,prices)
            kind='private'
        else:
            y=self.y
            kind='plain'
            if t:
                prices[x]=t[:-1]
                y+=(self.price_root(x),)
                kind='open'
            root=w.cut(y,check=False)[2]
            new=w.step(y,n,check=False)
            ids=tuple(range(len(y)-1))+(tuple(range(root,len(y)-1))*n if root>=0 else ())
            z=State(self.a,new,tuple(self.levels[j]for j in ids),
                    {i:prices[j]for i,j in enumerate(ids)if j in prices})
        assert z.real()==w.step(self.real(),n,check=False),(self,n,z.real())
        return z,kind


def actual(x,d,i):
    return d,(((x,bare),),)*(i+1)


@dataclass
class Tariff:
    d:int
    P:tuple
    first:tuple
    next:int|None
    multiplicity:int

    def quote(self,x,p,k,extra=0):
        if not k:
            h=((self.d,(((x,bare),(p,bare)),)),)
            j=(self.d,()) if self.next is None else actual(x,self.d,self.next)
            return h+tuple(actual(x,self.d,i)for i in self.first)+(j,)*(self.multiplicity+extra)
        inner=self.quote(x+1,p,k-1,extra+1)
        head=((x,bare),)+fee(p,self.P)+tuple((p,h)for h in inner)
        return ((self.d,(head,)),)

    def build(self,a,width):
        d,N,r,P=self.d,a.number,a.copies,self.P
        full=P+(d+1,);m=(len(P)+r)//r
        offset=r*m-len(P)-1
        s=r*m+r-1
        def D(x,k):return self.quote(x,s,k)
        def J(g,k):
            t=g+1
            part=(((g,bare),)+fee(s,P)+tuple((s,h)for h in D(t,k-1)),)
            if k==1:
                part+=tuple(fee(x-1,P)+tuple((x-1,h)for h in D(x,0))for x in range(t+1,t+1+width))
            else:
                q=t+1;b=q+1
                part+=(fee(t,P)+((t,D(q,k-1)[0]),)*2,
                       fee(q,P)+((q,D(b,k-1)[0]),(q,(d,J(b,k-1)))))
            return part
        B=((),)+tuple(fee(i,full)if(i+1)%r else
                      fee(i,P)+tuple((i,h)for h in self.quote(i+1,i,N,1)) for i in range(s))
        carry=(((s-1,(d+1,())),)if r>1 else ())
        if N:
            B+=(fee(s,P)+((s,D(s+1,N)[0]),)+carry,
                fee(s+1,P)+((s+1,D(s+2,N)[0]),(s+1,(d,J(s+2,N)))))
        else:
            B+=tuple(fee(x-1,P)+tuple((x-1,h)for h in self.quote(x,x-1,0))+carry for x in range(s+1,s+width+1))
        return B,offset


class Loaded(Cover):
    def __init__(self,state,B,f,tariff,clock):
        self.state=state
        self.tariff=tariff
        self.clock=clock
        super().__init__(state.y,state.a.d,B,f,state.levels,state.a.copies,state.a.P)

    def bound(self,p,k):
        x=self.f[p]+1
        return tuple(op.key(x,h)for h in self.tariff.quote(x,self.f[p],k))

    def J(self,g):
        if self.levels[g]:
            return super().J(g)
        return op.key(0,actual(0,self.d,self.clock[normalize(self.state.bags[g])]))

    def price(self,x,i,h,s=None):
        if s is None:s=self.S
        if (h and len(h)==2 and h[0][2]==self.d+1 and s.last(h[0][1])
                and (x in s.marks or x in s.owners) and not self.levels[x]):
            if x in s.marks:q=s.marks[x];g=x
            else:q=x;g=s.owners[x][0]
            U,_=self.charge(s,q,s.src[q],q)
            return self.pre+op.add(U,self.J(g))
        return super().price(x,i,h,s)
    def check(self,cert=False):
        f,s=self.f,self.S
        assert len(self.levels)==len(self.y)
        for x,p in s.src.items():
            for q,r in s.src.items():
                if p==r and q<x and s.a[x][q]>=op.channel(self.d,s.high[q][0],q,0):
                    assert self.levels[q]==self.levels[x], (self.y,q,x,p,self.levels)
            for g in s.path[x]:
                if s.src[g]==p:
                    assert self.levels[x]<self.levels[g],(self.y,x,g,self.levels)
        for g,q in self.S.marks.items():
            if not self.levels[g]:
                assert g not in s.groups
                continue
            c=self.col(g)
            p=s.src[g];x=f[g];a=f[q];k=self.levels[g]
            assert c[:self.b]==fee(a,self.P)+((a,op.unkey(x,self.D(p,g))),) and c[self.b][0]==a
            if g not in s.groups:assert self.J(g)==self.K(p)
            else:
                Z=self.J(g)
                assert self.bound(p,k-1)[0]<Z<self.bound(p,k)[0]
        for t,g in s.t.items():
            c=self.col(t)
            p=s.src[g];x=f[t];k=self.levels[g]
            assert c==((f[g],bare),)+fee(f[p],self.P)+tuple((f[p],op.unkey(x,h))for h in self.bound(p,k-1)),(t,g,c)
        for q,gs in s.owners.items():
            fees=[self.J(g)for g in gs]
            assert fees==sorted(fees,reverse=True)
        for x,C in enumerate(s.a):
            count=Counter(p for q,p,g in s.duties[x]if g is not None and self.levels[g]==0)
            for p in count:
                U,t=self.charge(s,x,p,x)
                assert U<=self.bound(p,0)
            paths=self.trace(x)
            if any(C) and x not in s.t:assert self.col(x)[0][1]!=bare,(x,self.y,self.col(x))
            for i,h in enumerate(C):
                if not h:continue
                P=self.price(x,i,h)
                assert s.path[x][:len(s.path[i])]==s.path[i]
                z=f[x]
                while z>f[i]:z=next((u for v,u in paths[z]if v>=P),-1)
                if z!=f[i]:
                    print('bad',x,i,h,P,self.y,self.f,op.disp(self.B)[:420])
                    raise ArithmeticError('missing BT path')
        if cert:assert bt_standard(bt.decode(self.B)),op.disp(self.B)[:420]
        return self


    def next(self,n,st,mode,check=False):
        f,s,d=self.f,self.S,self.d
        x=len(f)-1
        c=w.bad_root(s.a[x])
        y=st.y
        cap=None
        if mode=='private':
            f2=f
            rew=Loaded(st,self.B,f2,self.tariff,self.clock)
            W=rew.price(x,c,s.a[x][c])
            assert W<self.price(x,c,s.a[x][c])
            cap=self.cap(x,W,f[c])
            tr=Loaded(self.state,cap,f,self.tariff,self.clock)
            new=tr.cut(x,tr.col(x)[:-1])
            typ='private'
        elif mode=='open':
            gap=f[x]-f[c]
            f2=f+tuple(f[i]+2*j*gap for j in range(1,n+1)for i in range(c,x+1))
            U,_=self.charge(s,c,s.src[c],c)
            H=op.key(0,actual(0,self.d,self.clock[normalize(st.bags[x])]))
            for i in range(n+2):U=op.add(U,H)
            W=self.pre+U
            assert W<self.price(x,c,s.a[x][c])
            cap=self.cap(x,W,f[c])
            new=bt.step(cap,2*n+1)
            typ='open'
        elif x in s.t:
            g=s.t[x]
            assert c==s.marks[g] and self.levels[g]>0
            q=f[c];z=f[g];p=s.src[g]
            prev=self.col(g)[self.b][1][1][:f[x]-z-1]
            J=(d,prev) if prev else op.unkey(z,self.K(p))
            cut=self.col(g)[:self.b]+((q,J),)
            if n:
                cap=self.cut(g,cut+((q,bare),))
                new=bt.step(cap,n*2+1)
                gap=z-q
                f2=f[:x]+tuple(f[i]+2*j*gap for j in range(1,n+1)for i in range(c,x))
                typ="user"
            else:
                new=self.cut(g,cut)
                f2=f[:x];typ="user0"
        elif c<0 or not n:
            f2=f[:x]
            new=self.cut(x-1)if x else ()
            typ="drop"
        else:
            s2=tail.Y(y,d,self.depth,self.P)
            X=f[x];a=f[c];gap=X-a
            f2=f[:x]+tuple(f[i]+j*gap for j in range(1,n+1)for i in range(c,x))
            if x in s.marks and self.levels[x]:
                cap=self.cut(x,self.col(x)[:self.b]+((a,bare),))
                typ="mark"
            else:
                W=max((self.price(x,i,s2.a[x][i],s2)for i in range(c,x)),default=())
                if x in s.marks:W+=((d,()),)*(n-1)
                if s.a[x][c]!=w.extend((),s.roots[x],0):W=max(W,(op.token,))
                assert W<self.price(x,c,s.a[x][c]),(x,c,s.a[x][c],W,self.price(x,c,s.a[x][c]),self.y)
                cap=self.cap(x,W,a)
                typ="pay"
                if s.path[x]!=s.path[c]:typ="cross"
                elif c in s.marks:typ="clone"
                elif c in s.t:typ="fork"
                elif x in s.marks:typ="leaf"
                if any(h[0]==d and h[1] and len(h[1][0])>1 and h[1][0][1][1]!=bare for h in W):typ+="J"
            new=bt.step(cap,n)
        assert new<self.B
        if check and cap:
            assert bt_standard(bt.decode(cap)), ("bad cap",typ,op.disp(cap)[:620],self.y,n)
            assert reachable(bt.decode(self.B),bt.decode(cap))
        z=Loaded(st,new,f2,self.tariff,self.clock)
        if c>=0 and n and mode!='private':
            z=Loaded(st,z.cut(len(y)-1),f2,self.tariff,self.clock)
        return z.check(check),typ


def run(a,T,n,history,check=True):
    assert T and (not T[-1] or T[-1][-1]==1)
    s=State.source(a,T)
    assert s.real()==a.raw(T)
    t,_=s.move(n)
    states=[t];modes=[]
    for j in history:
        t,kind=t.move(j)
        states.append(t);modes.append(kind)
    keys=sorted({normalize(t)for u in [s]+states for t in u.bags.values()}|{()})
    clock={x:i for i,x in enumerate(keys)}
    pre=tuple(clock[normalize(t)]for t in T[:-1])
    last=clock[normalize(T[-1][:-1])] if T[-1] else None
    tar=Tariff(a.d,a.P,pre,last,n+(1 if T[-1] else 2))
    width=2*(len(T)-1)+(2*(n+1)if T[-1] else n+1)
    B,offset=tar.build(a,width)
    f=(0,)+tuple(range(offset+1,offset+len(states[0].y)))
    z=Loaded(states[0],B,f,tar,clock).check(check)
    stats=Counter()
    for j,kind,st in zip(history,modes,states[1:]):
        z,k=z.next(j,st,kind,check)
        stats[k]+=1
    return stats


def sample(N=50,seed=650):
    rng=Random(seed)
    atlas=[(),(1,),(1,1),(1,2,1),(1,2,5,1),(1,2,6,9,1),(1,2,7,15,1),(1,2,3,4,1),(1,2,5,11,1)]
    stats=Counter()
    for i in range(N):
        a=Frame(rng.choice(((1,),(2,),(3,1),(3,2),(2,2,1))),rng.randint(1,3),rng.randint(0,2))
        T=tuple(sorted(rng.choices(atlas,k=rng.choice((1,1,1,2,2,3))),key=normalize,reverse=True))
        n=rng.randint(0,2)
        z=State.source(a,T);hist=[]
        try:
            z,_=z.move(n)
            for _ in range(15):
                if not z.y or len(z.real())>48 or max(z.y)>2**30:break
                j=rng.choice([0,0,0,1,1,2])if z.bags.get(len(z.y)-1) else rng.choice([0,0,0,0,1,1,2])
                hist.append(j)
                z,_=z.move(j)
            stats.update(run(a,T,n,hist,i%10==0))
        except Exception:
            print("failure",a,T,n,hist,z.y,z.bags,flush=True);raise
    return stats


if __name__=='__main__':
    import sys
    print(sample(*map(int,sys.argv[1:])))
