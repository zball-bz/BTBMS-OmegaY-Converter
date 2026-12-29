"""两段直接单对之后，末用户向第一整额付款。末端指示见 direct_hot.md。"""
from __future__ import annotations
from dataclasses import dataclass
from collections import Counter
from random import Random

from full import weak_y as w,raw_steps as raw,grades as gr
from full.embedding import bt_standard
from low.native_bt import bt_step,show_bt
from experimental import cnf_upper as cn, fork_prefix as fp
from experimental.fan import plus,bare,K,L,opt
from experimental.fan_drop import bill
try:
    from .global_fork_cover import Frame
except ImportError:
    from global_fork_cover import Frame


@dataclass(frozen=True)
class Hot:
    D:int
    t:int
    k:int
    m:int=1
    prefix:tuple[int,...]=()

    def __post_init__(self):
        cn._valid(self.levels)
        if not (self.D>=self.t>=1 and -1<=self.k<self.t and self.m>=0):
            raise ValueError('须 D≥t≥1，−1≤k<t，m 非负')
        if not self.m and self.k+1!=self.t:raise ValueError('上端用最后一档')
    r=0
    stop=0
    @property
    def p(self):return len(self.head)
    @property
    def v(self):return self
    @property
    def d(self):return self.t-1
    @property
    def levels(self):return self.head+(self.t,)
    @property
    def head(self):return self.prefix+(self.D,)
    @property
    def step_width(self):return 1+self.m
    @property
    def cap(self):return self.main
    def label(self):return repr(self)
    @property
    def H(self):return plus((),0,self.D)
    @property
    def Q(self):return plus((),1,self.t)
    @property
    def C(self):return self.D,()
    @property
    def A(self):return K(self.t-1,0)+opt(self.t-1)
    @property
    def main(self):return self.A+L(0)
    @property
    def nominal(self):return L(self.D)+self.main
    def table(self):
        col=self.H,self.Q
        if not self.m:
            h=plus((),1,0)
            return fp.at_y(((),(self.H,),col,(self.H,h,h)),self.prefix)
        a=((),(self.H,))+tuple(col+(self.H,)*i for i in range(self.m))
        return fp.at_y(a+((self.H,plus((),1,self.k+1))+(self.H,)*self.m,),self.prefix)
    def form(self):
        b=(),bill(self.nominal,0,1)
        if not self.m:
            return fp.at_bt(b+(((1,self.C),(1,bare)),),self.prefix)
        sub=() if self.k<0 else K(self.t-1,0)+opt(self.k)
        for i in range(1,self.m+1):
            p=self.main if i<self.m else sub+L(0)
            b+=(((i,self.C),)+bill(p,0,i+1),)
        return fp.at_bt(b,self.prefix)
    def y(self):return w.decode(self.table())
    def bt(self):return gr.decode(self.form())
    def btstep(self,n):return gr.step(self.form(),n)
    def branch(self,n):return raw.step(self.table(),n)
    def upper(self):return Hot(self.D,self.t,self.t-1,0,self.prefix)
    def at(self,bt):return self.bt() if bt else self.y()


def allrows(Dmax=4,T=4,prefixes=False):
    for D in range(1,Dmax+1):
        for P in ([(),(D,),(D+1,D)] if prefixes else [()]):
            for t in range(1,D+1):
                for k in range(-1,t):
                    for m in range(1,T+1):yield Hot(D,t,k,m,P)


def identify(bt,data):
    z=tuple(data)
    if len(z)<3:raise ValueError('短于表头')
    if bt:
        f=gr.encode(z)
        c=f[1]
        j=next((i for i,(_,v)in enumerate(c)if v[1]),0)
        if not j or not f[-1]:raise ValueError('非本段第一实字')
        D=c[j-1][1][0];t=c[j][1][0]+1
        P=tuple(k for _,(k,h)in c[:j-1])
        m=len(z)-2
        if m==1 and f[-1][-1][0]==1:
            m=0;k=t-1
        else:
            slots=f[-1][j:-1]
            k=-1 if not slots else 0 if len(slots)==1 else slots[1][1][0]
    else:
        a=w.encode(z)
        j=next((i for i,h in enumerate(a[-2]) if not h or h[0][1]!=i or len(h)!=2),len(a[-2]))-1
        if j<1:raise ValueError('没有两次直付')
        P=tuple(w.degree(h)for h in a[-2][:j-1])
        D=w.degree(a[-2][j-1]);t=w.degree(a[-2][j])
        m=len(z)-j-2
        if m==1 and a[-1][-1]==plus((),j,0):
            m=0;k=t-1
        else:k=w.degree(a[-1][j])-1
    v=Hot(D,t,k,m,P)
    if v.at(bt)!=z:raise ValueError('不是规定的直接入口')
    return v


def to_y(b):return identify(True,b).y()
def to_bt(y):return identify(False,y).bt()


def start(v,n):
    if not v.m:raise ValueError('极限转正支再覆盖')
    a=v.branch(n)
    f=v.btstep(n+v.p)
    pos=tuple(i*v.step_width for i in range(v.p))+tuple(range(v.p*v.step_width,len(f)))
    return Frame(v,a,f,pos,{},v)


def run(D=3,T=3,cycles=4,seed=819,prefixes=True):
    st=Counter();rng=Random(seed)
    for v in allrows(D,T,prefixes):
        path=[]
        try:
            for n in range(3):
                z=start(v,n).check(st)
                for k in range(cycles):
                    x=z;path=[]
                    for j in range(22):
                        if not x.a:break
                        m=0 if len(x.a)>24 or len(x.f)>170 else rng.choice((0,0,1,1,2,3))
                        path.append(m)
                        x=x.move(m,st,k==0 and j<2);st['steps']+=1
                        if x.a:x.check(st)
        except Exception:
            print(v,n,v.y(),show_bt(v.bt()),path,flush=True);raise
        st['rows']+=1
    return st


def test(D=5,T=5,prefixes=True):
    st=Counter()
    for v in allrows(D,T,prefixes):
        try:
            assert w.standard(v.y()) and bt_standard(v.bt())
            assert identify(False,v.y())==identify(True,v.bt())==v
            st['pairs']+=1
            if v.k+1==v.t:
                u=v.upper()
                assert identify(False,u.y())==identify(True,u.bt())==u
                assert w.step(u.y(),v.m)==v.y()
                assert bt_step(u.bt(),v.m)==v.bt()
                st['edges']+=1
        except:print(v,v.y(),show_bt(v.bt()));raise
    return st

if __name__=='__main__':print(test(),flush=True);print(run())
