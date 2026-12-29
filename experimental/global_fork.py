"""非空全额层之后的同根地址及最后一次降根。"""
from __future__ import annotations
from dataclasses import dataclass
from collections import Counter
from random import Random
from full import grades as gr,weak_y as w,raw_steps as raw
from full.embedding import bt_standard
from low.native_bt import bt_step,show_bt
from experimental import fork_prefix as fp,fan_drop as fd
from experimental.fan import Fan,Pack,plus,prefix,bare,rename
from experimental.fan_drop import Drop
from experimental import cnf_upper as cn


def local_address(h,d,q,p):
    H=plus((),p,d+1)
    v=w.moved(h,0,q)
    return H[:-1]+(v[1:]if v[0][2]==d+1 else v)


def back(h,d,q,p):
    H=plus((),p,d+1)
    if h==H:return plus((),0,d+1)
    if not h or len(h)<3 or h[:1]!=H[:1]or h[1][1]<q:raise ValueError('没有同一最高行')
    tail=w.moved(h[1:],q,-q)
    return tail if h[1][1]==q else ((0,0,d+1),)+tail


@dataclass(frozen=True)
class Rooted:
    head:tuple[int,...]
    copies:int
    local:Drop

    def __post_init__(self):
        cn._valid(self.levels)
        if type(self.copies)is not int or self.copies<=0:raise ValueError('需要至少一层全额列')
        if self.local.case=='bare':raise ValueError('不把普通裸尾按此法升层')

    @property
    def v(self):return self.local.v
    @property
    def d(self):return self.local.d
    @property
    def p(self):return len(self.head)
    @property
    def r(self):return self.copies
    @property
    def q(self):return self.p+self.r
    @property
    def levels(self):return self.head+(self.d+1,)
    @property
    def H(self):return plus((),self.p,self.d+1)
    @property
    def D(self):return self.d+1,()
    def branch_fee(self,x,k):return local_address(x,self.d,k,self.p)
    def table(self):
        head=tuple(plus((),i,k)for i,k in enumerate(self.head))
        high=(self.H,)*(self.r+1)
        roles=tuple(self.branch_fee(h,self.q)for h in self.v.layout())
        z=head+high+roles
        if self.local.i==self.d+1:last=z
        else:
           last=head+(plus((),self.p,self.d),)+tuple(plus(self.H,i,self.d)for i in range(self.p+1,self.q))
           last+=(plus(self.H,self.q,self.local.i),)+roles
        return tuple(z[:i]for i in range(len(z)))+(last,)
    def form(self):
        top=((),)+tuple(((i,self.D),)for i in range(self.r))
        local=gr._move(self.local.form()[1:],lambda x:x+self.r)
        return fp.at_bt(top+local,self.head)
    def y(self):return w.decode(self.table())
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()


def identify(bt,t):
    t=tuple(t)
    if len(t)<3:raise ValueError('该项没有局部列')
    if bt:
        f=gr.encode(t,check=False)
        if not f[1]:raise ValueError('首行为空')
        levels=tuple(h[0]for _,h in f[1])
        if not levels or levels[-1]<1:raise ValueError('需要完整末次')
        head=levels[:-1]
        r=0
        while r+1<len(f) and f[r+1]==tuple((r,(k,()))for k in levels):r+=1
        if r==0 or r+1>=len(f):raise ValueError('没有全额后的局部项')
        core=((),)+tuple(c[len(head):]for c in f[r+1:])
        if any(any(p<r for p,h in c)for c in core):raise ValueError('引用了前一全额列')
        core=gr._move(core,lambda x:x-r)
        rec=Drop.read_form(core)
        if rec is None:raise ValueError('不是指定的同根列')
    else:
        a=w.encode(t,check=False)
        p=next((i-1 for i in range(1,len(a)-2)if a[i+1][i]and a[i+1][i][0][1]<i),-1)
        if p<0:raise ValueError('缺共同根')
        H=a[p+1][p]
        if not H or w.degree(H)<1:raise ValueError('缺最高行')
        d=w.degree(H)-1
        head=tuple(w.degree(x)for x in a[-2][:p])
        q=p
        while q+1<len(a[-2])and a[-2][q+1]==H:q+=1
        r=q-p
        if r<1:raise ValueError('没有全额后的局部项')
        core=tuple(tuple(back(x,d,q,p)for x in c[q:])for c in a[q:])
        rec=Drop.read_table(core)
        if rec is None:raise ValueError('不能复原同根列')
    v=Rooted(head,r,rec)
    if v.at(bt)!=t:raise ValueError('回读失败')
    return v


def to_bt(y):return identify(False,y).bt()
def to_y(b):return identify(True,b).y()


def entries(D=2,L=2,M=3,seed=88):
    rng=Random(seed)
    for local in fd.inputs(D,L,M):
        if local.case=='bare':continue
        r=rng.randint(1,3)
        k=local.d+1
        head=tuple(sorted((rng.randint(k,k+2)for _ in range(rng.randint(0,2))),reverse=True))
        yield Rooted(head,r,local)


def endpoints(D=2,L=2,M=3,seed=88):
    out=Counter()
    a={}
    for v in entries(D,L,M,seed):
        y=v.y();b=v.bt()
        try:
            assert y not in a and w.standard(y)and bt_standard(b)
            assert v==identify(False,y)==identify(True,b)
        except:
            print(v,y,show_bt(b),flush=True);raise
        a[y]=(b,v)
        out[v.local.case]+=1
    x=sorted(a)
    for y,z in zip(x,x[1:]):
        if not a[y][0]<a[z][0]:raise ValueError(y,z,a[y][1],a[z][1])
    return out


if __name__=='__main__':print(endpoints())
