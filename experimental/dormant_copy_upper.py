"""最高复制的同值叶。每束第一叶藏在主号的末高。"""
try:from .dormant_copy import *
except ImportError:from dormant_copy import *


class Rate(copies.Prices):
    def __init__(self,a,levels,r):
        self.a=a;self.r=r;self.v=levels;self.m=len(a)+5
        self.ps=tuple(map(cn.summary,a))
        self.d=levels[-1]-1
        self.hits={};self.src={};self.runs={}
        self.last_point={};self.leaf={};self.mark={};self.hidden=set()
        for q,c in enumerate(a):
            for p,h in enumerate(c):
                if h!=plus((),p,self.d+1) or not self.last(p):continue
                assert max(c)==h and q not in self.src
                self.src[q]=p
                path=(p,)+tuple(i for i in range(p+1,q)if c[i]==h)
                assert len(path)<=r+1
                self.hits[p,q]=path
                if len(path)==r:
                    z=path[-1]
                    self.last_point[p,q]=z
                    self.runs[p,q]=1+sum(self.last_point.get((p,t))==z and c[t]>=plus(h,t,self.d)for t in range(z+1,q))
                elif len(path)==r+1:
                    t=path[-1]; self.leaf[q]=t
                    assert (p,t)in self.last_point
                    assert c==a[t]+(h,)+((),)*(q-t-1)
                    assert not any(c1[q]for c1 in a[q+1:])
                    if t not in self.mark:
                        assert q==t+1
                        self.hidden.add(q)
                    self.mark[t]=q-t
    def charge(self,x,h,pos):
        if not h:return ()
        d=self.d;p=h[0][1]
        if len(h)==2 and h[0][2]==d+1 and self.last(p):
            y=self.leaf.get(x,x)
            if (p,y)in self.last_point:
                z=self.last_point[p,y]
                start=tuple((k,())for k in self.v[:-1])+(o.named(pos[z],d),)
                if y in self.mark:return start+(gr.key(J(d,0),0),)
                return start+((d,()),)*(self.runs[p,y]+2)
        return tuple(o.named(pos[z],k//2) if k%2 else (k//2,())for k,z in self.fee(x,h))


@dataclass
class Cover:
    v:Leaf
    a:tuple
    f:tuple
    pos:tuple
    def chart(self):return Rate(self.a,self.v.levels,self.v.r)
    def check(self,st,standard=False,*,allow_bare=False):
        T=self.chart();d=self.v.d
        assert {i for i,p in enumerate(self.pos)if p<0}==T.hidden
        fixed=tuple(p for p in self.pos if p>=0)
        assert len(self.pos)==len(self.a)and fixed[-1]==len(self.f)-1 and all(i<j for i,j in zip(fixed,fixed[1:]))
        if standard:assert bt_standard(gr.decode(self.f))
        stack=[]
        for x,c in enumerate(self.f):
            W=()
            line=[]
            if c and not allow_bare:assert c[0][1]!=B
            for p,h in c:
                W=o.add(W,gr.key(h,x));line.append((p,W))
            stack.append(line)
        for i,c in enumerate(self.a):
            if i in T.hidden:continue
            money={}
            x=self.pos[i]
            if i in T.mark:
                path=T.hits[T.src[i],i];z=path[-1]
                assert self.f[x][-1]==(self.pos[z],J(d,x)),(i,x,path,self.pos,self.f[x])
                assert gr.strength(self.f[x],x)==T.charge(i,c[T.src[i]],self.pos)
                st['held']+=1
            for p,h in enumerate(c):
                if not h:continue
                w0=T.charge(i,h,self.pos)
                money[h]=w0
                y=x
                while y>self.pos[p]:
                    y=next((q for q,v in stack[y]if v>=w0),-1)
                assert y==self.pos[p],(i,p,h,w0,x,y,self.pos,self.f[:6])
                st['fees']+=1
            fees=[money[h]for h in sorted(money)]
            assert all(x<y for x,y in zip(fees,fees[1:])),(i,fees)
        return self
    def step(self,n,st,cert=False):
        T=self.chart();d=self.v.d
        x=len(self.a)-1
        a=raw.step(self.a,n)
        c=w.bad_root(self.a[x]);f=self.f
        if x in T.hidden:
            z=len(f)-1
            t,h=f[z][-1]
            assert h==J(d,z)
            m=len(a)+5
            last=f[z][:-1]+((t,(d,())),)*m
            if n:last+=((t,B),)
            u=f[:-1]+(last,)
            if cert:assert reachable(gr.decode(f),gr.decode(u))
            if n:u=gr.step(u,n+1)
            pos=self.pos[:c]+tuple(z+j*(z-t)for j in range(n+1))
            u=u[:pos[-1]+1]
            st['first']+=1
            if n:st['open']+=1
            return Cover(self.v,a,u,pos)
        if not n or c<0:
            pos=self.pos[:-1]
            z=max(pos,default=-1)
            return Cover(self.v,a,f[:z+1],pos)
        base=self.pos[c];x0=self.pos[x];shift=x0-base
        if x in T.leaf:
            p=T.src[x];t=T.last_point[p,c]
            W=tuple((k,())for k in self.v.head)+(o.named(self.pos[t],d),)+((d,()),)*(len(a)+5)
            st['later']+=1
        else:
            W=max(T.charge(x,h,self.pos)for h in a[x][c:])
        assert W<T.charge(x,self.a[x][c],self.pos)
        u=write(f,base,W,n,cert)
        pos=self.pos[:-1]+tuple(z+j*shift if z>=0 else -1 for j in range(1,n+1)for z in self.pos[c:-1])
        z=max(pos)
        return Cover(self.v,a,u[:z+1],pos)


def single(v):
    assert not v.p
    return Cover(v,v.table(),v.form(),tuple(range(v.q+1))+(-1,)+tuple(range(v.q+1,v.q+v.m)))


def run(N=300,seed=433,cert=True):
    st=Counter();rng=Random(seed)
    for k in range(N):
        d=rng.randrange(4);m=rng.randint(1,5);r=rng.randint(1,4)
        v=Leaf((d+1,),r,m);path=[]
        try:
            x=single(v).check(st)
            for j in range(24):
                if not x.a:break
                n=0 if len(x.a)>27 or len(x.f)>170 else rng.choice((0,0,1,1,2,3))
                path.append(n)
                flag=cert and j<3 and k%7==0
                x=x.step(n,st,flag);st['steps']+=1
                if x.a:x.check(st,flag)
        except:
            print(v,path,flush=True);raise
        st['rows']+=1
    return st

if __name__=='__main__':print(run(150))


def initial(v,n,st,cert=False):
    if not v.p:return single(v).step(n,st,cert)
    a=v.table()
    pos=(-1,)*v.p+tuple(range(v.r+1))+(-1,)+tuple(range(v.r+1,v.r+v.m))
    t=Cover(v,a,v.form(),pos).step(n+1,st,cert)
    z=t.pos[v.q+(n+1)*v.m]
    W=tuple((k,())for k in v.head)
    f=write(t.f[:z+1],0,W,v.p,cert)
    pos=tuple(i*z for i in range(v.p))+tuple(-1 if x<0 else x+v.p*z for x in t.pos[v.p:v.q+(n+1)*v.m])
    return Cover(v,t.a[:len(pos)],f[:max(pos)+1],pos)


def mixed(N=300,seed=224):
    st=Counter();rng=Random(seed)
    for k in range(N):
        d=rng.randrange(4);m=rng.randint(1,5);r=rng.randint(1,4)
        P=tuple(sorted((rng.randint(d+1,d+2)for _ in range(rng.randrange(3))),reverse=True))
        v=Leaf(P+(d+1,),r,m);n=rng.randint(1,3)
        path=[n]
        try:
            x=initial(v,n,st,k%9==0).check(st,k%9==0)
            assert x.a==raw.step(v.table(),n)
            for j in range(25):
                if not x.a:break
                n=0 if len(x.a)>25 or len(x.f)>125 else rng.choice((0,0,1,1,2,3))
                path.append(n)
                flag=j<3 and k%15==0
                x=x.step(n,st,flag);st['steps']+=1
                if x.a:x.check(st,flag)
        except:print(v,path,flush=True);raise
        st['rows']+=1
    return st
