"""直接双根，以第一根的最高对重开。紧接的各用户至少付 H(q,0)。"""
try:
    from .direct_shadow_root import Root,Compact,cn,w,gr,fp,raw,bill,K,L,opt,bare,plus,discount,stem
    from .direct_shadow_mix import Seam,write,read
    from .raw_spacer import spacer
except ImportError:
    from direct_shadow_root import Root,Compact,cn,w,gr,fp,raw,bill,K,L,opt,bare,plus,discount,stem
    from direct_shadow_mix import Seam,write,read
    from raw_spacer import spacer
from dataclasses import dataclass
from collections import Counter
from random import Random
from full.embedding import bt_standard
from low.native_bt import show_bt

@dataclass(frozen=True)
class Pivot(Compact):
    def __post_init__(self):
        cn._valid(self.levels)
        if not self.D>=self.t>=1 or self.a<1:raise ValueError('次数或宽度')
        if not plus(self.H,1,0)<=self.mu<self.H:raise ValueError('第一费')
        look=raw.Lookup(self.pre)
        if not look.available(2,self.mu) or not look.available(1,self.theta):raise ValueError('价不在本位')
        if not look.floor(1,self.mu)<=self.theta<self.H:raise ValueError('主费')
    @property
    def residual(self):return self.theta
    @property
    def width(self):return 1+self.m
    def table(self):
        b=self.pre
        g=tuple(w.moved(self.mu,2,i)for i in range(self.a))
        t=b[:2]+tuple(b[2]+g[:i]for i in range(self.a))
        return fp.at_y(t+((self.H,self.theta)+g,),self.prefix)
    def form(self):
        b=(),self.G(0)
        for i in range(1,self.m+1):
            z=discount(self.Z,0,0)if i==self.m else L(self.D)+K(self.d,0)+opt(self.d)
            b+=(bill(discount(self.W,0,0),i,i+1)+bill(z+L(0),0,i+1),)
        return fp.at_bt(b,self.prefix)

def variants(D=3,M=2):
    for d in range(1,D+1):
        H=plus((),0,d)
        for t in range(1,d+1):
            for j in range(d+1):
                s=plus(H,1,j) if j<d else H
                for g in ([s]if j<d else [])+[plus(s,2,u)for u in range(j)]:
                    for k in range(j-int(w.root(g)==2),d):
                        for a in range(1,M+1):yield Pivot(d,t,g,plus(H,1,k),a,())

def sample(rng,D=5):
    d=rng.randint(1,D);t=rng.randint(1,d)
    P=tuple(sorted((rng.randint(d,d+1)for _ in range(rng.randrange(3))),reverse=True))
    j=rng.randint(0,d);H=plus((),0,d)
    h=plus(H,1,j)if j<d else H
    g=plus(h,2,rng.randrange(j))if j==d or j and rng.choice((0,1)) else h
    k=rng.randrange(j-int(w.root(g)==2),d)
    return Pivot(d,t,g,plus(H,1,k),rng.randint(1,4),P)

def start(v,n):
    a=v.branch(n)
    needs=int(v.selfpaid and v.a>1)
    pp=len(v.prefix)
    L=n+needs*(n+1)
    f=v.btstep(pp+L)
    for j in range(L,-1,-1):f=spacer(f,(pp+j)*v.width,v.head)
    pos=tuple(i*v.width for i in range(pp))+tuple(range(pp*v.width,len(f)))
    marks={}
    if v.selfpaid:
        for j in range(n+1):
            p=pp+j*(v.a+2)
            q=p+1;g=q+1
            fee=w.moved(stem(v.mu),0,p)
            for i in range(v.a):marks[g+i]=(fee,q,(w.degree(v.mu),)*v.a)
            if needs:
                g0=pos[g];cut=pos[-3]
                W=tuple((k,())for k in v.prefix)+read(v.W[:-1],{0:pos[p],1:pos[q]})
                delta=cut-g0
                f=write(f[:cut+1],g0,W,v.a-1,False)
                pos=pos[:g+1]+tuple(g0+k*delta for k in range(1,v.a))+tuple(x+delta*(v.a-1)for x in pos[g+1:-3])
    return Seam(v,a,f[:pos[-1]+1],pos,marks,v)

def test(D=3,M=2):
    st=Counter();pairs={}
    for v in variants(D,M):
        try:
            assert w.standard(v.y()) and bt_standard(v.bt())
            pairs[v.y()]=v.bt();st['terms']+=1
            start(v,2).check(st)
        except:print(v,v.y(),show_bt(v.bt()));raise
    k=sorted(pairs)
    for y,z in zip(k,k[1:]):
        if pairs[y]>=pairs[z]:raise AssertionError((y,z,show_bt(pairs[y]),show_bt(pairs[z])))
    return st

def moves(N=150,seed=553):
    rng=Random(seed);st=Counter()
    for _ in range(N):
        v=sample(rng);path=[]
        try:
            assert w.standard(v.y()) and bt_standard(v.bt())
            for n in range(3):
                z=start(v,n).check(st)
                for k in range(3):
                    x=z;path=[]
                    for j in range(26):
                        if not x.a:break
                        m=0 if len(x.a)>22 or len(x.f)>180 else rng.choice((0,0,1,1,2,3))
                        path.append(m)
                        x=x.move(m,st);st['steps']+=1
                        if x.a:x.check(st)
            st['rows']+=1
        except:print(v,n,path,v.y(),show_bt(v.bt()));raise
    return st

if __name__=='__main__':print(test(),flush=True);print(moves())

def recognize(bt,term):
    from experimental.fan import letter
    from experimental.m_open import add
    u=tuple(term)
    if bt:
        f=gr.encode(u)
        s=next(i for i,(p,h)in enumerate(f[1])if h[1])
        D=f[1][s-1][1][0];t=f[1][s][1][0]+1
        P=tuple(h[0]for p,h in f[1][:s-1])
        H=plus((),0,D)
        m=len(f)-2
        z=f[-1][len(P):-1]
        j=next((i for i,(p,h)in enumerate(z)if p!=m),len(z))
        W=letter(z[:j])
        if W[0]!=(D-1,0):raise ValueError('不是本根首号')
        Ls=tuple(a for a,w0 in W[1:])
        if not Ls or len(Ls)==1 and Ls[0]:
            k=Ls[0]if Ls else 0
            mu=plus(H,1,k)
            n=m
        else:
            k=Ls[0]if Ls[0]else 0
            mu=plus(plus(H,1,k+1)if k+1<D else H,2,Ls[-1])
            n=len(Ls)-bool(k)
        for new in letter(z[j:]):W=add(W,new)
        if j<len(z):k=W[-1][0]
        v=Pivot(D,t,mu,plus(H,1,k),n,P)
    else:
        a=w.encode(u)
        r=next((i for i,h in enumerate(a[-2])if not h or h[0][1]!=i or len(h)!=2),len(a[-2]))
        P=tuple(w.degree(h)for h in a[-2][:r-2])
        D,t=(w.degree(h)for h in a[-2][r-2:r])
        z=fp.peel_y(a,P)
        v=Pivot(D,t,z[-1][2],z[-1][1],len(z)-3,P)
    if v.at(bt)!=u:raise ValueError('不在首根复位类')
    return v

def to_bt(y):return recognize(False,y).bt()
def to_y(b):return recognize(True,b).y()

def dual(N=800,seed=834):
    rng=Random(seed)
    for _ in range(N):
        v=sample(rng)
        try:assert v==recognize(True,v.bt())==recognize(False,v.y())
        except:print(v,v.y(),show_bt(v.bt()));raise
    return N
