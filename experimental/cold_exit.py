"""局部主点只剩第一次地址，用户也按其严格前驱计费。"""
from __future__ import annotations
from dataclasses import dataclass
from collections import Counter
from random import Random
from full import weak_y as w,raw_steps as raw,grades as gr
from full.embedding import bt_standard
from low.native_bt import bt_step,show_bt,_word,_prefix
try:
    from .early_global import Foreign,plus,bare
    from .global_fork_cover import Frame,align
    from .early_global_checks import inspect
except ImportError:
    from early_global import Foreign,plus,bare
    from global_fork_cover import Frame,align
    from early_global_checks import inspect


@dataclass(frozen=True)
class Cold:
    levels:tuple[int,...]
    r:int
    @property
    def d(self):return self.levels[-1]-1
    @property
    def p(self):return len(self.levels)-1
    @property
    def q(self):return self.p+self.r
    @property
    def H(self):return plus((),self.p,self.d+1)
    @property
    def rate(self):
        return plus((),0,self.d) if self.r==1 else plus(plus((),0,self.d+1),self.r-1,self.d)
    @property
    def basic(self):return Foreign(self.levels,self.r,self.rate,self.d,self.r)
    @property
    def v(self):return self
    @property
    def stop(self):return self.r
    @property
    def m(self):return 1
    @property
    def head(self):return self.levels[:-1]
    @property
    def width(self):return 2
    @property
    def step_width(self):return 2
    @property
    def cap(self):return self.basic.cap
    @property
    def D(self):return self.d+1,()
    def label(self):return repr(self)
    def table(self):
        t=self.basic.table()
        g=t[-1][-1]
        first=tuple(plus((),i,k)for i,k in enumerate(self.head))
        low=(plus((),self.p,self.d),)+tuple(plus(self.H,i,self.d)for i in range(self.p+1,self.q))
        return t[:-1]+(first+low+(plus(self.H,self.q,0),g),)
    def form(self):
        f=self.basic.form()
        last=tuple(t for t in f[-1]if t[0]==self.r+1)
        return f[:-1]+(last+((self.r,bare),),)
    def branch(self,n):return gr.step(self.form(),n)
    def y(self):return w.decode(self.table())
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()


def identify(bt,t):
    t=tuple(t)
    if len(t)<4:raise ValueError('列数不足')
    if bt:
        f=gr.encode(t,check=False)
        L=tuple(h[0]for i,h in f[1]);r=len(f)-3
    else:
        a=w.encode(t,check=False)
        p=next((j-1 for j in range(1,len(a)-2)if a[j+1][j]and a[j+1][j][0][1]<j),-1)
        if p<0:raise ValueError('无最高行')
        L=tuple(w.degree(h)for h in a[-2][:p+1]);r=len(t)-p-3
    q=Cold(L,r)
    if q.at(bt)!=t:raise ValueError('不在冷出口族')
    return q


def begin(v,n,cert):
    a=raw.step(v.table(),n)
    f=v.branch(n+int(bool(v.head)))
    f,pos=align(v,f,len(a)-v.p,cert)
    return Frame(v,a,f,pos,{},v)


def ports(v,counts):
    start=raw.step(v.table(),v.d+16)
    # 实际原序号从复制根开始整体动一次，留足纯哨。
    sig=plus((),v.p,v.d+1)
    a=raw.cap(start,v.p,sig,1)
    off=len(start)-1-v.p
    p=v.p+off
    q=v.q+off+6
    g=q+1
    q0=q-4
    c=q-2
    X=tuple(range(q+2,len(a)-1,2))[:v.d+3]
    Q=a[-1][g]
    H=plus((),p,v.d+1)
    assert a[-1][p]==H and a[-1][q]==Q
    assert Q==w.moved(v.rate,0,p)
    assert Q>one0(0)
    # 指定低身份、F 整证书、两个模型中都要读的纯码及实际附加阶段。
    low=one0(0)
    controls=[(c,Q),(q0,Q),(X[0],low)]
    for i in range(v.d):
       h=plus(Q if not i else h,X[i+1],v.d-1-i)
       controls.append((X[i+1],h))
    assert all(a[-1][x]>=h and raw.Lookup(a).available(x,h)for x,h in controls)
    b=raw.cap(a,g,Q,1)
    gap=len(a)-1-g
    g1=g+gap
    assert b[g1][q]==H and b[g1][g]
    y=raw.cap(b,q,H,4,g1)
    step=len(b)-1-q
    Y=y[:q+3*step+1]
    endpoint=len(Y)-1
    for j in (0,1):
       t=q+j*step;u=g+j*step
       assert Y[endpoint][t]>=plus(H,t,v.d)
       assert Y[endpoint][u] and Y[u][t]==H
       for x,h in controls:
           moved=x+j*step if x>=q else x
           target=w.moved(h,q,j*step)
           assert Y[endpoint][moved]>=target and raw.Lookup(Y).available(moved,target),(v,x,h,target)
           counts['signed']+=1
       counts['arms']+=1
    counts['max']=max(counts['max'],len(Y))


def one0(z):return plus((),z,0)


def test(D=3,R=3,N=6,seed=391):
    counts=Counter();rng=Random(seed)
    for d in range(D+1):
        for r in range(1,R+1):
            for P in [(),(d+1,), (d+2,d+1)]:
                v=Cold(P+(d+1,),r)
                assert identify(True,v.bt())==identify(False,v.y())==v
                assert bt_standard(v.bt()) and w.standard(v.y())
                ports(v,counts)
                counts['rows']+=1
                for l in range(4):
                    b=v.branch(l)
                    assert bt_step(v.bt(),l)==gr.decode(b)
                    root=begin(v,l,l<2).check(counts)
                    for _ in range(N):
                        f=b;x=root
                        for j in range(24):
                            if f:
                                inspect(f,v,l,counts)
                                counts['states']+=1
                                data=bt_step(gr.decode(f),rng.choice((0,0,1,1,2,3)))
                                k=len(tuple(_word(data)))
                                if k>800:f=()
                                elif k>125:f=gr.encode(_prefix(data,rng.randint(1,k-1)),check=False)
                                else:f=gr.encode(data,check=False)
                            if x.a:
                                n=0 if len(x.a)>20 else rng.choice((0,0,1,1,2))
                                x=x.move(n,counts)
                                if x.a:x.check(counts)
                                counts['steps']+=1
    return counts

if __name__=='__main__':print(test())


def pair_block(v,slots=2):
    init=raw.step(v.table(),10)
    a=raw.cap(init,v.p,v.H,1)
    off=len(init)-1-v.p
    p=v.p+off
    q=v.q+off+4;g=q+1
    Q=a[-1][g];H=plus((),p,v.d+1)
    d1=len(a)-1-g
    b=raw.cap(a,g,Q,1)
    d2=len(b)-1-q
    z=raw.cap(b,q,H,2*slots+4,g+d1)
    right=tuple(q+j*d2 for j in range(2,2*slots+4))
    z=z[:right[-1]+1]
    x=q+d2;h=g+d2
    earlier=[]
    for _ in range(2*slots):
        assert z[h][x]==H and z[-1][h]
        old=x
        z,right,f=raw.insert(z,right,x,H,h)
        x,h=f(x),f(h)
        earlier.append(old)
        assert z[h][x]==H and z[-1][h]
        assert all(q<t<x and z[x][t]>=plus(H,t,v.d) and z[-1][t]>=plus(H,t,v.d) for t in earlier)
    return len(z)
