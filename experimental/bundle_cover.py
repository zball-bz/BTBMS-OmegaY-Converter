"""不同末数同一个高位的定价。对照独立原生复制及完整 BT 父栈。"""
from __future__ import annotations
from collections import Counter
from dataclasses import dataclass,field
from random import Random
from full.lower_row import Bundle,Tier,Three,B,gr,w
from full import raw_steps as raw
from .fork_rows_cover import write,cn,o,word
from .fork_neighbor_checks import val
from .sibling_cover import compact,moved
from .equal_cover import State as First,one
from low.native_bt import reachable

def strength(q,p):
    return gr.strength(q.main(p,p+1),p+1)

@dataclass
class State:
    z:Bundle
    full:tuple
    slots:dict
    pos:tuple
    f:tuple
    low:dict=field(default_factory=dict)

    def profile(self):
        s=self.slots
        self.a,self.picks,self.idx=compact(self.full,{g+j for g,(_,n)in s.items()for j in range(1,n+1)})
        assert len(self.a)==len(self.pos)
        self.roles={self.idx[g]:(self.idx[p],i) for g,(p,i)in s.items()}
        self.lo={self.idx[p]:h for p,h in self.low.items()}
        self.count={}
        for g,(p,i)in sorted(self.roles.items()):
            if i>=self.z.m:continue
            q=self.z.labels[i]
            if q.t<0:continue
            a=self.a[g]
            count=0
            for k in range(p+1,g):
                if a[k]<w.extend(one(p,q.j),k,0):continue
                assert k in self.roles
                rt,b=self.roles[k]
                assert rt==p and b<self.z.m
                t=self.z.labels[b]
                assert t.j==q.j and 0<=t.t<=q.t,(self.z,g,k,q,t,a[k])
                if a[k]==q.price(p,k):count+=1
            self.count[g]=count

    def cost(self,x,h):
        if not h:return ()
        z=self.z
        d=z.d
        p,u=h[0][1:]
        P=self.pos[p]
        def poly(seq,e):
            v=cn.price(seq,((),)*(len(self.a)+1),(e,))
            return tuple(o.named(self.pos[j],k//2)if k%2 else (k//2,())for k,j in v)
        if u==d+1 and len(h)==2:
            assert self.roles[x][0]==p
            a=strength(z.first,P)
            if not z.hidden or self.roles[x][1]:return a
            if z.first.phase=='+':return a[:-1]
            return val(d,d,P)+word((z.first.t,)*(self.count[x]+2))
        if p in self.lo:
            e,k=self.lo[p]
            return word((e,)*k)+poly(h,e)
        if len(h)==2:return val(d,u,P)
        g=h[1][1]
        if g in self.count and self.roles[g][0]==p:
            q=z.labels[self.roles[g][1]]
            if q.j==u:
                return val(d,u-1,P)+word((q.t,)*self.count[g])+poly(h[1:],q.t)
        return val(d,0,P)+poly(h,u)

    def last(self):
        if not self.pos:return -1
        n=self.slots.get(self.picks[-1],(-1,0))[1]
        return self.pos[-1]+max(n-self.z.hidden,0)

    def audit(self,st):
        self.profile()
        assert self.last()+1==len(self.f)
        z=self.z
        rows=[]
        for x,c in enumerate(self.f):
            W=()
            fees=[]
            for p,h in c:
                W=o.add(W,gr.key(h,x));fees.append((p,W))
            rows.append(fees)
        for t,x in enumerate(self.a):
            for j,a in enumerate(x):
                if a==one(j,z.d+1):assert t in self.roles and self.roles[t][0]==j
        for g,(p,n)in self.slots.items():
            x=self.pos[self.idx[g]]
            y=self.pos[self.idx[p]]
            assert self.full[g][p]==one(p,z.d+1)
            if n and z.hidden:
                assert rows[x][-1]==(y,strength(z.first,y))
                assert self.f[x][-1][1]==z.first.main(y,x)[-1][1]
            if n<z.m:
                q=z.labels[n]
                E=q.price(p,g)
                assert all(c[g]<=E for c in self.full[g+n+1:]),(g,n,q,E,self.full[g+n+1:])
                if q.t>=0:
                    assert all(h<E for h in self.full[g][p+1:]),(q,g,p,self.full[g])
            if n:
                for j,q in enumerate(z.labels[:n],1):
                    a=self.full[g+j]
                    assert w.bad_root(a)==(p if q.phase=='+' else g),(p,g,a,q)
                    assert a[p]==one(p,q.i)
                    assert all(not v[g+j] for v in self.full[g+j+1:])
                    assert a[p+1:g]==self.full[g][p+1:g],(p,g,n,j,a,self.full[g])
                    if j>z.hidden:
                        i=x+j-z.hidden
                        assert self.f[i]==q.row(y,x,i),(g,p,q,self.f[i],q.row(y,x,i))
                        st['marker']+=1
        for x,c in enumerate(self.a):
            prev=()
            for h in sorted(set(c)):
                if h:
                    W=self.cost(x,h)
                    assert prev<W,(x,c,h,W,prev)
                    prev=W
            for p,h in enumerate(c):
                if not h:continue
                W=self.cost(x,h)
                i=self.pos[x]
                while i>self.pos[p]:
                    i=next((j for j,v in rows[i]if v>=W),-1)
                assert i==self.pos[p],(x,p,h,W,self.pos,self.a[x])
                st['paid']+=1
        return self

    def open(self,g,n,st,cert):
        z=self.z
        p,k=self.slots[g]
        q=z.labels[k-1]
        root=p if q.phase=='+' else g
        L=len(self.full)-1-root
        slots=moved({**self.slots,g:(p,k-1)},root,L,n)
        lo={r:v for r,v in self.low.items()if r<p}
        a=raw.step(self.full,n)
        c=self.idx[root]
        b=self.pos[c]
        st['open'+q.phase]+=1
        if k<z.m and q.phase!=z.labels[k].phase:st['switch']+=1
        f=self.f
        if z.hidden and k==1:
            if q.phase=='+':
                st['expose+']+=1
                v=First(next_equal(z),self.full,{},self.pos,self.f)
                f,pos=v.unroll_high(c,g,p,n,st,cert)
            else:
                st['expose-']+=1
                x=self.pos[-1]
                y=self.pos[self.idx[p]]
                t=gr.step(f,len(a)+6)
                V=t[:-1]+(t[-1][:-1]+((y,B),),)
                f=gr.step(V,n+1)
                pos=self.pos[:-1]+tuple(x+j*(x-y)for j in range(n+1))
        else:
            if q.phase=='-':
                t=gr.step(f,len(a)+6)
                f=t[:-1]+(t[-1][:-1]+((b,B),),)
            dx=len(f)-1-b
            f=gr.step(f,n)
            pos=self.pos+tuple(j*dx+i for j in range(1,n+1)for i in self.pos[c:])
        return State(z,a,slots,pos,f,lo)

    def move(self,n,st,cert=False):
        z=self.z
        x=len(self.full)-1
        g=self.picks[-1]
        if g<x:
            out=self.open(g,n,st,cert)
        else:
            a=raw.step(self.full,n)
            k=w.bad_root(self.full[-1])
            s=moved({u:v for u,v in self.slots.items() if u<x},k,x-k,n)
            low=moved({p:(p,e)for p,e in self.low.items()if p<x},k,x-k,n)
            low={p:v for p,(r,v)in low.items()}
            if not n or k<0:
                out=State(z,a,s,self.pos[:-1],self.f,low)
                st['erase']+=1
            else:
                c=self.idx[k]
                base=self.pos[c]
                dx=self.pos[-1]-base
                pos=self.pos[:-1]+tuple(b+j*dx for j in range(1,n+1)for b in self.pos[c:-1])
                out=State(z,a,s,pos,(),low)
                out.profile()
                y=len(self.a)-1
                assert out.a==raw.step(self.a,n)
                W=max(self.cost(y,h)for h in out.a[y][c:])
                assert W<self.cost(y,self.a[-1][c]),(W,c,self.a[-1])
                out.f=write(self.f,base,W,n,cert)
                st['walk']+=1
        out.profile()
        out.f=out.f[:out.last()+1]
        assert out.f<self.f
        if cert:
            assert reachable(gr.decode(self.f),gr.decode(out.f))
            st['cert']+=1
        st['steps']+=1
        return out

def next_equal(z):
    from full.third_repeat import Equal
    return Equal(z.a,z.items[0])

def start(z,n=1):
    a=w.encode(z.y())
    f=z.form()
    if z.leaf<=2:return State(z,a[:z.m+2],{1:(0,z.m)},(0,1),f[:z.m+2-z.hidden])
    width=z.m+1-z.hidden
    if z.leaf==z.a+1:
        s={1+j*(z.m+1):(0,z.m)for j in range(n+1)}
        pos=(0,)+tuple(1+j*width for j in range(n+1))
        return State(z,raw.step(a,n),s,pos,gr.step(f,n))
    lo={i*(z.m+2):(z.leaf-3,i)for i in range(n+1)}
    s={p+1:(p,z.m)for p in lo}
    pos=tuple(j*(width+1)+k for j in range(n+1)for k in (0,1))
    v=gr.step(f,n+3)
    f=gr.step(v[:-1]+(v[-1][:-1]+((0,B),),),n)
    return State(z,raw.step(a,n),s,pos,f,lo)

def sample(a,m,n,rng,leaf=0):
    top=Three(a,1).top
    for i in range(n):
        r=rng.randint(2,m)
        b=tuple(sorted((rng.randint(a+2,top)for _ in range(r)),reverse=True))
        L=0 if not leaf else a+1 if i%3==0 else rng.randint(3,a)
        yield Bundle(a,b,L)

def test(a=4,N=100,m=5,seed=308,L=42,leaf=0):
    rng=Random(seed)
    st=Counter()
    for i,z in enumerate(sample(a,m,N,rng,leaf)):
        path=[]
        for n in (1,2):
            s=start(z,n)
            try:
                for j in range(L):
                    s.audit(st)
                    if not s.full:break
                    k=n if not j else 0 if len(s.f)>74 or len(s.full)>31 else rng.choice([0,0,0,0,1,1,1,2])
                    path.append(k)
                    r=s.move(k,st,i%13==0 and j<4)
                    s=r
                st['terms']+=1
            except:
                print('FAIL',i,n,z,path,flush=True)
                print('rt',s.slots,'pos',s.pos,s.low,flush=True)
                print('bt',gr.format_compact(s.f)[:406],flush=True);raise
    print(st)
if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))

