"""第二个直接单对的用户，以第一个直接单对的真延长向后付款。"""
from dataclasses import dataclass
from full import weak_y as w,raw_steps as raw,grades as gr
from full.embedding import bt_standard
from low.native_bt import show_bt,bt_step
from experimental import cnf_upper as cn,fork_prefix as fp,fan
from experimental.fan import plus,K,L,opt,bare,prefix as stem
from experimental.fan_drop import bill
from collections import Counter
from random import Random
try:
    from .global_fork_cover import Frame,read
    from .direct_hot import Hot
    from .early_global import tariff
except ImportError:
    from global_fork_cover import Frame,read
    from direct_hot import Hot
    from early_global import tariff

@dataclass(frozen=True)
class Line(Hot):
    j:int=0
    h:int|None=None
    def __post_init__(self):
        super().__post_init__()
        if not self.m or not 0<=self.j<=self.D:raise ValueError('需要一个早次')
        if self.h is not None and (not 0<=self.h<self.j or self.m!=1):raise ValueError('不在单个用户的范围')
        if self.h is None and self.j==self.D:raise ValueError('整价另用上一稿')
    @property
    def rate(self):
        s=self.H if self.j==self.D else plus(self.H,1,self.j)
        return s if self.h is None else plus(s,2,self.h)
    @property
    def W(self):
        return tariff(self.rate,self.D-1,1,2)
    def table(self):
        u=(self.H,self.Q)
        h=self.rate
        a=((),(self.H,))+tuple(u+(h,)*i for i in range(self.m))
        return fp.at_y(a+((self.H,plus((),1,self.k+1))+(h,)*self.m,),self.prefix)
    def form(self):
        b=(),bill(self.nominal,0,1)
        sub=() if self.k<0 else K(self.t-1,0)+opt(self.k)
        W=tuple((d,0 if x==1 else x)for d,x in self.W)
        for i in range(1,self.m+1):
            q=self.main if i<self.m else sub+L(0)
            b+=(bill(W,i,i+1)+bill(L(self.D)+q,0,i+1),)
        return fp.at_bt(b,self.prefix)
    def top(self):
        if self.h is not None:raise ValueError('暂不处理成串的自付')
        if self.j+1<self.D:price=plus(plus(self.H,1,self.j+1),2,0)
        else:price=plus(self.H,2,0)
        tab=((),(self.H,),(self.H,self.Q))
        A=raw.Lookup(tab)
        u=tab+(tuple(A.floor(i,price)for i in range(3)),)
        W=tuple((d,0 if x==1 else x)for d,x in self.W)
        f=self.form()[:2]+(tuple((1,(d,()))for d in self.prefix)+bill(W,1,2)+((1,bare),),)
        return w.decode(fp.at_y(u,self.prefix)),gr.decode(f)


def allrows(Dmax=4,T=3):
    for D in range(1,Dmax+1):
        for t in range(1,D+1):
            for j in range(D+1):
                for h in ([] if j==D else [None])+list(range(j)):
                    for k in range(-1,t):
                        for m in range(1,2 if h is not None else T+1):yield Line(D,t,k,m,(),j,h)


def test(D=3,T=3):
    cnt=Counter()
    for v in allrows(D,T):
        try:
            assert bt_standard(v.bt()) and w.standard(v.y())
            if v.h is None and v.k==v.t-1:
                a,b=v.top()
                assert w.standard(a)and bt_standard(b)
                assert w.step(a,v.m)==v.y() and bt_step(b,v.m)==v.bt(),(w.step(a,v.m),show_bt(bt_step(b,v.m)))
                cnt['edges']+=1
            cnt['pairs']+=1
        except:print(v,v.y(),show_bt(v.bt()));raise
    return cnt


class Seam(Frame):
    def price(self,h,x=None):
        if not h:return ()
        k=cn.first_gap(self.ps[h[0][1]],self.group.levels)
        if k!=len(self.group.prefix):return super().price(h,x)
        P=tuple((i,())for i in self.group.prefix)
        D=self.group.D
        if len(h)==2 and w.degree(h)==D:return P+((D,()),)
        # 同一个早对的严格延长使用随锚号移动的价格。
        t=D
        out=()
        for i,(_,r,j)in enumerate(h[:-1]):
            if j<t:out+=(o.named(self.pos[r],t-1),)
            if len(h)==i+2:return P+out+(((j,()),)if j or j==t else ())
            q=h[i+1][1]
            J=h[:i+1]+(w.END,)
            if q in self.marks and J==self.marks[q][0]:
                _,a,tail=self.marks[q]
                if j==t or a>r:out+=(o.named(self.pos[a],j-1),)
                if j>1:out+=((j-1,()),)
                cnt=cn.first_gap(self.gam[q],tail)
                out+=tuple((k,())for k in tail[:cnt]);t=tail[cnt]
            else:t=j
    def move(self,n,st,cert=False):
        a=super().move(n,st,cert)
        return Seam(a.v,a.a,a.f,a.pos,a.marks,a.group)


from experimental import m_open as o


def start(v,n):
    a=v.branch(n)
    f=v.btstep(n+v.p)
    pos=tuple(i*v.step_width for i in range(v.p))+tuple(range(v.p*v.step_width,len(f)))
    marks={}
    if v.h is not None:
        for i in range(n+1):
            q=v.p+i*v.step_width
            price=w.moved(w.moved(stem(v.rate),0,len(v.prefix)),v.p,i*v.step_width)
            marks[q+1]=(price,q,(v.h,))
    return Seam(v,a,f,pos,marks,v)


def run(D=3,T=2,seed=824):
    st=Counter();rng=Random(seed)
    for v in allrows(D,T):
        path=[]
        try:
            for n in (1,2,3):
                z=start(v,n).check(st)
                for k in range(3):
                    x=z;path=[]
                    for j in range(22):
                        if not x.a:break
                        m=0 if len(x.a)>18 or len(x.f)>170 else rng.choice((0,0,1,1,2,3))
                        path.append(m)
                        x=x.move(m,st,k==0 and j<2);st['steps']+=1
                        if x.a:x.check(st)
        except:print(v,v.y(),show_bt(v.bt()),path,flush=True);raise
        st['rows']+=1
    return st

if __name__=='__main__':print(test(),flush=True);print(run())
