"""四位上段两类入口在原生树上的覆盖重放。"""
from dataclasses import dataclass
from collections import Counter
from random import Random
from .paid_four import Paid as Task,band,Three,w,gr,B,plus
from .fan import prefix
from .fork_rows_cover import write,o,word
from .fork_neighbor_checks import val
from full import raw_steps as raw
from low.native_bt import reachable

def visible(v,n):
    a=v.tab
    z=v.z
    N=v.s
    t=raw.step(a,n)
    f=v.f
    if f[-1][-1][1]!=B:
        b=gr.step(f,n+8)
        f=gr.step(b[:-1]+(b[-1][:-1]+((N,B),),),n)
    else:f=gr.step(f,n)
    assert len(t)==len(f),(t,f)
    users={j+1:j for j in ((0,) if N else range(0,len(t),3))}
    marked={(2+i*(3-N)):((i*3 if N==0 else 0),(i*(3-N)+1 if N<2 else 1)) for i in range(n+1)}
    if N==1:users={g:0 for g in range(1,len(t),2)}
    return Test(v,t,f,tuple(range(len(t))),users,marked)


@dataclass
class Test:
 v:Task
 a:tuple
 f:tuple
 pos:tuple
 users:dict
 marked:dict

 def update(self):
    v=self.v
    z=self.v.z
    a=self.a
    pos=self.pos
    self.zn={}
    for x,(p,g)in self.marked.items():
        if not v.selfpaid:continue
        self.zn[x]=sum(self.marked.get(t)==(p,g)and a[x][t]==self.charge_z(p,g,t)for t in range(g+1,x))
 def invoke(self,h,p,g,x):
    return tuple((t,(p,g,x)[i],e)for t,i,e in h[:-1])+(w.END,)if h else ()
 def charge_z(self,p,g,x):
    return self.invoke(self.v.mu,p,g,x)
 def price(self,x,h,skip=False):
    v=self.v;z=v.z;d=v.d
    pos=self.pos
    if not h:return ()
    p,u=h[0][1:]
    P=pos[p]
    def poly(t,e):
        u=()
        for _,j,r in t[:-1]:
            if r<e:u+=(o.named(pos[j],e-1),)
            elif len(t)==2:return ((e,()),)
            e=r
        return u+word((e,)*bool(e))
    # 非空原列上的金额
    if not skip and x in self.marked:
        s,g=self.marked[x]
        if h==self.invoke(v.X,s,g,x):return v.relocate(v.Z,pos[s],pos[g])
    if len(h)==2:
        if u==d+1:return v.relocate(v.G,P,P)
        return val(d,u,P)
    if v.selfpaid:
        for j in range(1,len(h)-1):
            t=h[j][1]
            if t in self.marked:
                r,g=self.marked[t]
                U=self.charge_z(r,g,t)
                if prefix(U)==h[:j]+(w.END,):
                    b=self.price(x,self.invoke(v.mark,r,g,t),True)
                    k=w.degree(v.mu)
                    b=tuple(c for c in b if c>=(k,()))
                    return b+word((k,)*self.zn[t])+poly(h[j:],k)
    t=h[1][1]
    if self.users.get(t)==p and z.t>=0 and z.j==u:
        if v.active:
            return val(d,0 if z.k==z.j else z.j-1,P)+poly(h[1:],z.k)
        return val(d,z.j-1,P)+poly(h[1:],z.t)
    return val(d,0,P)+poly(h,u)
 def audit(self,st):
    self.update()
    assert len(self.a)==len(self.pos) and len(self.f)==max(self.pos,default=-1)+1
    stack=[]
    for x,c in enumerate(self.f):
        W=();s=[]
        for u,h in c:
            W=o.add(W,gr.key(h,x));s.append((u,W))
        stack.append(s)
    for x,c in enumerate(self.a):
        old=()
        for h in sorted(set(c)):
            if h:
                u=self.price(x,h)
                assert old<u,('order',x,h,old,u,c)
                old=u
        for i,h in enumerate(c):
            if not h:continue
            u=self.price(x,h)
            k=self.pos[x]
            while k>self.pos[i]:
                k=next((j for j,M in stack[k] if M>=u),-1)
            assert k==self.pos[i],('payment',i,x,h,u,stack[self.pos[x]])
            st['payments']+=1
    return self
 def step(self,n,st,cert=False):
    t=raw.step(self.a,n)
    root=w.bad_root(self.a[-1])
    x=len(self.a)-1
    u={g:p for g,p in self.users.items() if g<x}
    m={g:p for g,p in self.marked.items() if g<x}
    if root<0 or not n:
       a=self.pos[:-1]
       return type(self)(self.v,t,self.f[:a[-1]+1]if a else (),a,u,m)
    G=self.pos[root];diff=self.pos[x]-G
    for j in range(1,n+1):
        move=lambda t:t if t<root else t+j*(x-root)
        for g,p in self.users.items():
            if root<=g<x:u[move(g)]=move(p)
        for y,(p,g)in self.marked.items():
            if root<=y<x:m[move(y)]=(move(p),move(g))
    pos=self.pos[:-1]+tuple(y+j*diff for j in range(1,n+1) for y in self.pos[root:-1])
    z=type(self)(self.v,t,(),pos,u,m)
    z.update()
    W=()
    for j in range(n):
        b=j*(x-root)
        U=max(z.price(x+b,h) for h in t[x+b][root+b:])
        pay=tuple((d,gr._move(h,lambda j0:(0,j0[1]-j*diff)if j0[0]==0 and j0[1]>=G+j*diff else j0)) for d,h in U)
        W=max(W,pay)
    assert W<self.price(x,self.a[x][root]),('price',W,self.price(x,self.a[x][root]),x,root)
    f=write(self.f,G,W,n,cert)
    st['steps']+=1
    z.f=f[:pos[-1]+1]
    return z

def muCap(v,F,x):
    j=-1
    T=F[x]
    if v.active and T[-1][0]!=T[0][0]:
        T=tuple(t for t in T if t[0]==T[0][0])
    return gr.strength(T,x)
def folded(v,n,cert=False):
    t=raw.step(v.tab,n)
    f=v.f
    s=v.s
    z=v.z
    users={j+1:j for j in ((0,) if s else range(0,len(t),3))}
    marked={(2+i*(3-s)):((i*3 if s==0 else 0),(i*(3-s)+1 if s<2 else 1)) for i in range(n+1)}
    if s==1:users={g:0 for g in range(1,len(t),2)}
    if s==2:
        h=1 if v.active else 0
        T=gr.step(f,n+8)
        U=T[:-1]+(T[-1][:-1]+((h,B),),)
        F=gr.step(U,n+1)
        pos=(0,1)+tuple(2+j*(2-h)for j in range(n+1))
        F=F[:pos[-1]+1]
    else:
        m=2-s
        F=gr.step(f,n*2+1)
        pos=tuple(range(len(F)))
        for j in range(n):
            first=2+j*(m+1);x=pos[first]
            cut=pos[-m]
            u=muCap(v,F,x)
            F=write(F[:cut+1],x,u,1,cert)
            pos=pos[:first+1]+(cut,)+tuple(y+cut-x for y in pos[first+1:-m])
        pos=pos[:len(t)]
        F=F[:pos[-1]+1]
    if cert:assert reachable(gr.decode(f),gr.decode(F))
    return Z(v,t,F,pos,users,marked)

class Z(Test):
 def price(self,x,h,skip=False):
    v=self.v
    if not skip and x in self.marked:
        p,g=self.marked[x]
        if h==self.invoke(v.X,p,g,x):
            cap=self.price(x,self.charge_z(p,g,x),True)
            return cap+(word((w.degree(v.mu),)) if v.s==2 else ())
    return super().price(x,h,True)

def make(v,n,check=False):
    if v.folded:s=folded(v,n,check)
    elif v.cut:s=visible(v,n)
    else:raise ValueError('已有其它单独入口')
    if check:assert reachable(v.bt(),gr.decode(s.f))
    return s

def choices(a,samples=0,seed=4819):
    rng=Random(seed)
    for b in range(a+2,Three(a,1).top):
        hi=band(a,b)[0]
        if not samples or hi-b<=samples+4:cs=range(b+2,hi+1)
        else:cs=sorted({b+2,b+3,hi-1,hi,*(rng.randint(b+2,hi)for _ in range(samples))})
        for c in cs:
            q=Task(a,b,c)
            if not q.extension:yield q

def run(a,N=0,L=26,seed=8487,mode=0):
    rng=Random(seed)
    st=Counter()
    for i,v in enumerate(choices(a,N,seed)):
        if mode in (1,2) and mode!=int(v.folded)+1:continue
        for n in (1,2):
            path=[n]
            try:
                cert=not st['visits']%19
                s=make(v,n,cert)
                s.audit(st)
                st['visits']+=1
                st['folded'if v.folded else 'visible']+=1
                if v.active:st['active']+=1
                if v.active and v.c==v.b+2:st["border"]+=1
                if cert:st['entry']+=1
                for step in range(L):
                    if not s.a:break
                    j=0 if len(s.a)>23 or len(s.f)>110 else rng.choice((0,0,0,1,1,2,3))
                    path.append(j)
                    test=cert and step<4
                    t=s.step(j,st,test)
                    assert t.f<s.f
                    if test:
                        assert reachable(gr.decode(s.f),gr.decode(t.f))
                        st['cert']+=1
                    t.audit(st)
                    st['all']+=1
                    s=t
            except:
                print('bad',v,v.z.spec,v.fam,path,gr.format_compact(v.f),flush=True)
                raise
    print(a,st,flush=True)
if __name__=='__main__':
    import sys
    run(*map(int,sys.argv[1:]))

