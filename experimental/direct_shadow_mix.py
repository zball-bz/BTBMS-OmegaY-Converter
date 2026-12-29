"""两笔直接地址以后，付到第一根的严格低格；普通同胞或单组自付。"""
from dataclasses import dataclass
from collections import Counter
from random import Random
from full import weak_y as w,raw_steps as raw,grades as gr
from low.native_bt import bt_step,show_bt
from full.embedding import bt_standard
from experimental.fan import plus,K,L,opt,bare,prefix as stem
from experimental.fan_drop import bill
from experimental import fork_prefix as fp,cnf_upper as cn
from experimental.three import letter as J0
try:
    from .direct_hot import Hot
    from .cooled import next_fee,tariff
    from .direct_seam import Seam
    from .global_fork_cover import write,read
except ImportError:
    from direct_hot import Hot
    from cooled import next_fee,tariff
    from direct_seam import Seam
    from global_fork_cover import write,read

def discount(u,z,x):
    return tuple((d,z if r==0 else x if r==1 else -1)for d,r in u)


@dataclass(frozen=True)
class Compact:
    r=0
    D:int
    t:int
    mu:tuple
    theta:tuple
    a:int=1
    prefix:tuple[int,...]=()

    def __post_init__(self):
        cn._valid(self.levels)
        if not self.D>=self.t>=1 or self.a<0:raise ValueError('次数或宽度')
        if not self.mu or self.mu[0][1]or self.mu[0][2]>=self.D or w.root(self.mu)>2:raise ValueError('第一根的严格低地址')
        if not self.theta or self.theta>self.Q or self.theta<=self.mu:raise ValueError('第二位置末列未控制')
        if not raw.Lookup(self.pre).available(1,self.theta):raise ValueError('控制费不可用')
        if not self.a and self.theta!=self.Q:raise ValueError('端点取满价')
    @property
    def H(self):return plus((),0,self.D)
    @property
    def Q(self):return plus((),1,self.t)
    @property
    def pre(self):return (), (self.H,), (self.H,self.Q)
    @property
    def residual(self):return raw.Lookup(self.pre).floor(1,self.theta,True)
    @property
    def levels(self):return self.prefix+(self.D,self.t)
    @property
    def d(self):return self.t-1
    @property
    def head(self):return self.prefix+(self.D,)
    @property
    def p(self):return len(self.head)
    @property
    def C(self):return (self.D,())
    @property
    def v(self):return self
    @property
    def cap(self):return K(self.d,0)+opt(self.d)+L(0)
    @property
    def m(self):return 1 if self.selfpaid else self.a
    @property
    def selfpaid(self):return w.root(self.mu)==2
    @property
    def width(self):return self.m+1
    @property
    def W(self):
        return tariff(self.mu,self.D-1,1,2)+(L(w.degree(self.mu))*(self.a-1) if self.selfpaid else ())
    @property
    def V(self):
        u=self.residual
        if u==self.H:return L(self.D)
        if u>self.H:return L(self.D)+K(self.d,1)+opt(w.degree(u))
        return tariff(u,self.D-1,1,2)
    @property
    def Z(self):
        a=self.W;b=self.V
        if b<=a:return ()
        i=cn.first_gap(a,b)
        return b[i:]
    @property
    def late(self):return self.residual>=self.H
    @property
    def limit(self):return Compact(self.D,self.t,self.mu,self.Q,0,self.prefix)
    def label(self):return repr(self)
    def G(self,x):return ((x,self.C),)+bill(K(self.d,x)+opt(self.d)+L(0),x,x+1)
    def M(self,x):return self.G(x),bill(K(self.D-1,x),x+1,x+2)
    def table(self):
        b=self.pre
        if not self.a:
            h=next_fee(self.mu,2)
            lookup=raw.Lookup(b)
            return fp.at_y(b+(tuple(lookup.floor(i,h) for i in range(3)),),self.prefix)
        s=self.theta
        rates=tuple(w.moved(self.mu,2,i)for i in range(self.a))
        a=b[:2]+tuple(b[2]+rates[:i]for i in range(self.a))
        return fp.at_y(a+((min(self.H,raw.Lookup(b).floor(0,s)),s)+rates,),self.prefix)
    def form(self):
        b=((),)+self.M(0)+(((0,self.C),),self.G(3))
        W=discount(self.W,0,3)
        if not self.a:
            last=bare
            if self.selfpaid:
                h=w.degree(self.mu);last=J0(5,h+1);W=W[:-1]
                if W[-1]==(h,-1):W=W[:-1]
            b+=(bill(W,4,5)+((4,last),),)
        else:
            for i in range(1,self.m+1):
                Z=discount(self.Z,0,3)if i==self.m else L(self.D)+K(self.d,3)+opt(self.d)
                b+=(bill(W,3+i,4+i)+bill(Z+L(0),3,4+i),)
        return fp.at_bt(b,self.prefix)
    def y(self):return w.decode(self.table())
    def bt(self):return gr.decode(self.form())
    def btstep(self,n):return gr.step(self.form(),n)
    def branch(self,n):return raw.step(self.table(),n)
    def at(self,bt):return self.bt()if bt else self.y()


def rates(D):
    H=plus((),0,D)
    for j in range(D):
        h=plus((),0,j)
        yield h
        for k in range(j):
            b=plus(h,1,k)
            yield b
            for s in range(k):yield plus(b,2,s)
            yield plus(h,2,k)


def choices(D,t):
    for j in range(D+1):
        h=plus((),0,j)
        yield h
        for k in range(j):yield plus(h,1,k)
    for k in range(t+1):yield plus((),1,k)


def cases(Dmax=3,N=3):
    for D in range(1,Dmax+1):
        for t in range(1,D+1):
            for mu in rates(D):
                for theta in choices(D,t):
                    if theta<=mu:continue
                    for a in range(1,N+1):yield Compact(D,t,mu,theta,a)


def sample(rng,Dmax=5):
    D=rng.randint(1,Dmax);t=rng.randint(1,D)
    P=tuple(sorted((rng.randint(D,D+2)for _ in range(rng.randint(0,2))),reverse=True))
    h=rng.choice(tuple(rates(D)))
    k=rng.choice(tuple(x for x in choices(D,t)if x>h))
    return Compact(D,t,h,k,rng.randint(1,4),P)


def test(D=3,M=3):
    st=Counter();pairs={}
    for v in cases(D,M):
        try:
            assert w.standard(v.y()) and bt_standard(v.bt())
            assert v.branch(1)[2+v.a][1]==v.residual
            if v.theta==v.Q:
                u=v.limit
                assert w.standard(u.y())and bt_standard(u.bt())
                assert u.branch(v.a)==v.table(),(u.y(),w.decode(u.branch(v.a)),v.y())
                if v.selfpaid:
                    assert bt_step(u.bt(),v.a-1)<v.bt()<bt_step(u.bt(),v.a+3)
                else:assert u.btstep(v.a)==v.form()
                pairs[u.y()]=u.bt()
                st['edges']+=1
            st['rows']+=1
            pairs[v.y()]=v.bt()
        except:print(v,v.y(),show_bt(v.bt()));raise
    q=sorted(pairs)
    for y,z in zip(q,q[1:]):
        if pairs[y]>=pairs[z]:
            raise AssertionError(('order',y,show_bt(pairs[y]),z,show_bt(pairs[z])))
    else:return st


def begin(v,n,cert=False):
    a=v.branch(n)
    needs=int(v.selfpaid and v.a>1)
    f=v.btstep(n+needs*(n+1)+int(bool(v.prefix)))
    n0=len(f)-(v.width if v.prefix else 0)
    base=0
    if v.prefix:
        W=tuple((k,())for k in v.prefix)
        f=write(f[:n0+1],0,W,len(v.prefix),cert)
        base=len(v.prefix)*n0
    pos=tuple(i*n0 for i in range(len(v.prefix)))+(base,)+tuple(range(base+3,base+n0))
    marks={}
    if v.selfpaid:
        for j in range(n+1):
            q=v.p+j*(v.a+1)
            g=q+1
            fee=w.moved(w.moved(stem(v.mu),0,len(v.prefix)),v.p,j*(v.a+1))
            for i in range(v.a):marks[g+i]=(fee,q,(w.degree(v.mu),)*v.a)
            if needs:
                anchor=pos[g];cut=pos[-2]
                W=tuple((k,())for k in v.prefix)+read(v.W[:-1],{0:pos[v.p-1],1:pos[q]})
                delta=cut-anchor
                f=write(f[:cut+1],anchor,W,v.a-1,cert)
                pos=pos[:g+1]+tuple(anchor+k*delta for k in range(1,v.a))+tuple(x+delta*(v.a-1)for x in pos[g+1:-2])
    return Seam(v,a,f[:pos[-1]+1],pos,marks,v)


def moves(N=120,Dmax=4,seed=321):
    rng=Random(seed);st=Counter()
    for _ in range(N):
        v=sample(rng,Dmax);path=[]
        try:
            for n in range(3):
                z=begin(v,n,n==0).check(st)
                for attempt in range(2):
                    x=z;path=[]
                    for j in range(23):
                        if not x.a:break
                        m=0 if len(x.a)>22 or len(x.f)>200 else rng.choice((0,0,1,1,2,3))
                        path.append(m)
                        x=x.move(m,st,attempt==0 and j<2);st['steps']+=1
                        if x.a:x.check(st)
            st['rows']+=1
        except:print(v,v.y(),show_bt(v.bt()),n,path);raise
    return st




def unmark(W):
    return tuple((j,-1 if p<0 else 0 if p==0 else 1 if p==3 else -2)for j,p in W)


def raw_rate(D,word,terminal=None):
    if not word or word[0]!=(D-1,0):raise ValueError('首对不对')
    n=next((i for i,(j,x)in enumerate(word)if x<0),len(word))
    prev=0
    if n==2:
        if word[1][1]!=1:raise ValueError('第二实字')
        deg=word[1][0]+1
        a=plus((),0,deg)
        prev=1
    elif n==1:
        deg=D
        a=()
    else:raise ValueError('实名过多')
    last=tuple(j for j,x in word[n:])
    if terminal is None and len(last)<=1 and (not last or last[0]):
        return plus(a,prev,last[0]if last else 0),1
    if n!=2:raise ValueError('没有自付的提前号')
    if terminal is None:
        k=last[0]
        h=last[-1]
        count=len(last)-bool(k)
    else:
        k=last[0]if last else terminal
        h=terminal;count=0
    if k+1<deg:a=plus(a,1,k+1)
    return plus(a,2,h),count


def take_y(y):
    a=w.encode(y)
    if len(a)<4:raise ValueError('列数不足')
    q=next((i for i,h in enumerate(a[-2])if not h or h[0][1]!=i or len(h)!=2),len(a[-2]))-1
    if q<1:raise ValueError('缺少两个直接号')
    P=tuple(w.degree(h)for h in a[-2][:q-1])
    D=w.degree(a[-2][q-1]);t=w.degree(a[-2][q])
    z=fp.peel_y(a,P);m=len(z)-3
    if m==1 and w.bad_root(z[-1])==2:
        mu=raw.Lookup(z).floor(2,z[-1][2],True)
        return Compact(D,t,mu,plus((),1,t),0,P)
    return Compact(D,t,z[3][2],z[-1][1],m,P)


def take_bt(b):
    from experimental.fan import letter
    from experimental.m_open import add
    f=gr.encode(b)
    if len(f)<6 or not f[1]or not f[-1]:raise ValueError('列数不足')
    j=next((i for i,(p,z)in enumerate(f[1])if z[1]),0)
    if j<1:raise ValueError('缺少表头')
    P=tuple(z[0]for p,z in f[1][:j-1])
    D=f[1][j-1][1][0];t=f[1][j][1][0]+1
    H=plus((),0,D)
    head=f[-1][len(P):]
    if head[-1][0]==4:
        h=head[-1][1]
        a,_=raw_rate(D,unmark(letter(head[:-1])),h[0]if h!=bare else None)
        return Compact(D,t,a,plus((),1,t),0,P)
    l=next((i for i,(p,z)in enumerate(head)if p==3),len(head))
    W=unmark(letter(head[:l]))
    a,m=raw_rate(D,W)
    if w.root(a)!=2:m=len(f)-5
    Z=unmark(letter(head[l:-1]))
    if not Z:
        theta=raw.Lookup(((),(H,))).floor(1,a)
    elif Z[0]==(D,-1):
        theta=H if len(Z)==1 else plus((),1,Z[2][0] if len(Z)>2 else 0)
    else:
        for h in Z:W=add(W,h)
        if W[0][1]==1:
            theta=plus(H,1,W[1][0]if len(W)>1 else 0)
        else:theta=raw_rate(D,W)[0]
    return Compact(D,t,a,plus((),1,0)if theta==H else next_fee(theta,1),m,P)


def identify(bt,t):
    x=tuple(t)
    try:
        v=take_bt(x)if bt else take_y(x)
        if v.at(bt)==x:return v
    except (ValueError,IndexError,AssertionError,TypeError):pass
    raise ValueError('不属于两段直付的第一根低费列')


def to_bt(y):return identify(False,y).bt()
def to_y(b):return identify(True,b).y()


def dual(N=900,Dmax=5,seed=975):
    rng=Random(seed);st=Counter()
    for _ in range(N):
        p=sample(rng,Dmax)
        for v in (p,p.limit):
            try:
                assert identify(True,v.bt())==identify(False,v.y())==v
            except:print(v,v.y(),show_bt(v.bt()));raise
            st['limit'if not v.a else 'main']+=1
    return st

if __name__=='__main__':print(test(),flush=True);print(moves(),flush=True);print(dual())
