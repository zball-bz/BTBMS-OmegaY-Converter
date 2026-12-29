"""在深位之前的早层发价，支持最后一位在自己的位置上自付。"""
from __future__ import annotations
from dataclasses import dataclass
from random import Random
from collections import Counter
from full import raw_steps as raw, weak_y as w, grades as gr
from low.native_bt import show_bt,bt_step
from full.embedding import bt_standard
from experimental import cnf_upper as cn, fork_prefix as fp
from experimental.fan import plus,bare,L,K,opt,prefix,Pack
from experimental.fan_drop import bill


def tariff(h,d,q,g):
    t=d+1
    spent=()
    parent=-1
    for i,(_,x,j)in enumerate(h[:-1]):
        if x==g:
            if t==d+1 or parent<q:spent+=K(t-1,q)
            if t>1:spent+=L(t-1)
            return spent+L(j)
        if j<t:spent+=K(t-1,x)
        elif i or j!=d+1:raise ValueError('真延长次数未降')
        parent=x;t=j
    return spent+opt(t)


def child(t,x,d,k,is_full=False):
    return ((t,(d,(((x,bare),(t,bare)),))),)+(((t,(k,())),)if k else())+(((t,bare),)if is_full else())


@dataclass(frozen=True)
class Foreign:
    levels:tuple[int,...]
    r:int
    mu:tuple
    k:int
    s:int
    m:int=1
    extra:tuple=()

    def __post_init__(self):
        cn._valid(self.levels)
        if not self.levels or self.d<0:raise ValueError("正的末次")
        if type(self.r)is not int or self.r<1 or type(self.s)is not int or not 0<=self.s<=self.r:raise ValueError("层数或收尾越界")
        if type(self.k)is not int or not 0<=self.k<=self.d:raise ValueError("局部次数超界")
        if type(self.m)is not int or self.m<1:raise ValueError("高位数")
        h=plus((),0,self.d+1)
        if not self.mu or self.mu[0][1]or not self.mu<plus(h,self.r,0):raise ValueError('要求早于最小本号')
        t=()
        for _,a,k in self.mu[:-1]:t=plus(t,a,k)
        if t!=self.mu or w.root(t)>self.r+1:raise ValueError('不是可用地址')
        if self.selfpaid and self.m!=1:raise ValueError('自付时只写一组')
        if self.extra:
            if not self.selfpaid:raise ValueError('普通费不附次数串')
            cn._valid((w.degree(t),)+self.extra)
    @property
    def d(self):return self.levels[-1]-1
    @property
    def head(self):return self.levels[:-1]
    @property
    def p(self):return len(self.head)
    @property
    def q(self):return self.p+self.r
    @property
    def v(self):return self
    @property
    def step_width(self):return self.width
    @property
    def stop(self):return self.s
    def label(self):return repr(self)
    @property
    def cap(self):return K(self.d,0)+opt(self.d)+L(0)
    @property
    def selfpaid(self):return w.root(self.mu)>self.r
    @property
    def H(self):return plus((),self.p,self.d+1)
    @property
    def D(self):return self.d+1,()
    @property
    def width(self):return self.r-self.s+1+self.m
    @property
    def fee(self):return tariff(self.mu,self.d,self.r,self.r+1)+tuple((k,-1)for k in self.extra)
    @property
    def ywidth(self):return self.width+len(self.extra)
    def table(self):
        p,q=self.p,self.q
        head=tuple(plus((),i,k)for i,k in enumerate(self.head))
        h=self.H
        target=w.moved(self.mu,0,p)
        users=(target,)*self.m+tuple(plus(prefix(target),q+i+2,k)for i,k in enumerate(self.extra))
        common=head+(h,)*(self.r+1)+users
        if self.s<self.r:
            end=(h,)*(self.s+1)+tuple(plus(h,t,self.d)for t in range(p+self.s+1,q))+(plus(h,q,self.k),)
        elif self.k==self.d:end=(h,)*(self.r+1)
        else:
            end=(plus((),p,self.d),)+tuple(plus(h,t,self.d) for t in range(p+1,q))+(plus(h,q,self.k+1),)
        return tuple(common[:j]for j in range(len(common)))+(head+end+users,)

    def form(self):
        r=self.r
        b=((),)+tuple(((i,self.D),)for i in range(r))
        for i in range(self.m+1):
            x=r+1+i
            c=bill(self.fee,x-1,x)if i else ()
            c+=child(r,x,self.d,self.d if i<self.m else self.k,i<self.m)
            if i==self.m:c+=((self.s,bare),)
            b+=(c,)
        return fp.at_bt(b,self.head)
    def bt(self):return gr.decode(self.form())
    def y(self):return w.decode(self.table())
    def at(self,bt):return self.bt()if bt else self.y()
    def branch(self,n):return gr.step(self.form(),n)


def addresses(d,r):
    H=plus((),0,d+1)
    def visit(h):
        yield h
        for i in range(w.root(h)+1,r+2):
            for j in range(w.degree(h)):
                a=plus(h,i,j)
                if a<plus(H,r,0):yield from visit(a)
    for j in range(d+1):yield from visit(plus((),0,j))
    for i in range(1,r):
        for j in range(d+1):yield from visit(plus(H,i,j))


def sample(rng,d=3,r=3,repeat=3):
    d=rng.randint(0,d);r=rng.randint(1,r)
    mu=rng.choice(list(addresses(d,r)))
    P=tuple(sorted((rng.randint(d+1,d+2)for _ in range(rng.randint(0,2))),reverse=True))
    return Foreign(P+(d+1,),r,mu,rng.randrange(d+1),rng.randrange(r+1),1 if w.root(mu)>r else rng.randint(1,repeat))


def test(N=700,seed=332):
    out=Counter();rng=Random(seed)
    points={}
    for _ in range(N):
        v=sample(rng)
        try:
            a=v.y();b=v.bt()
            assert w.standard(a) and bt_standard(b)
            assert a not in points or points[a][0]==b
            points[a]=b,v
        except:print(v,v.table(),show_bt(v.bt()));raise
        out['self'if v.selfpaid else 'foreign']+=1
    keys=sorted(points)
    for y,z in zip(keys,keys[1:]):
        if points[y][0]>=points[z][0]:raise AssertionError((points[y][1],points[z][1]))
    return out




def decode_fee(d,r,w0):
    from experimental.fan import letter
    if not w0:return ()
    seq=letter(w0)
    t=next((i for i,(j,k)in enumerate(seq)if k<0),len(seq))
    if not t or t+2<len(seq)or any(k>=0 for j,k in seq[t:]):return ()
    if seq[0][0]!=d:return ()
    a=plus((),0,d+1)if seq[0][1]>0 else ()
    try:
        for i in range(t-1):
            a=plus(a,seq[i][1],seq[i+1][0]+1)
    except ValueError:return ()
    n0=seq[t-1][1]
    tails={0,1}
    if t<len(seq):tails.update([seq[t][0],seq[t][0]+1])
    ans=[]
    for j in [None]+sorted(tails):
        for more in ([False,True]if t<len(seq)else [False]):
            if j is None and not more:continue
            try:
                v=a if j is None else plus(a,n0,j)
                if more:v=plus(v,r+1,seq[-1][0])
                if v and tariff(v,d,r,r+1)==seq:ans.append(v)
            except (ValueError,IndexError):pass
    return tuple(set(ans))


def _foreign(bt,t):
    t=tuple(t)
    if len(t)<4:raise ValueError('列数不足')
    if bt:
        z=gr.encode(t,check=False)
        if not z[1]or not z[-1]or z[-1][-1][1]!=bare:raise ValueError('首末形状不合')
        levels=tuple(h[0]for g,h in z[1])
        r=0
        while r+1<len(z)and z[r+1]==tuple((r,u)for b,u in z[1]):r+=1
        m=len(z)-r-2
        if m<1:raise ValueError('无用户')
        slot=z[-1][len(levels)-1:]
        debit=tuple((b,h)for b,h in slot if b==r+m)
        s=z[-1][-1][0]
        extra=slot[len(debit)+1:-1]
        k=extra[0][1][0]if extra else 0
        candidates=[]
        for a in range(len(debit)):
            if a and (m>1 or debit[-a][1][1]):break
            try:
                for code in decode_fee(levels[-1]-1,r,debit[:len(debit)-a]):
                    candidates.append((code,tuple(h[0] for _,h in debit[len(debit)-a:])))
            except (ValueError,TypeError,IndexError):continue
    else:
        a=w.encode(t,check=False)
        p=next((j-1 for j in range(1,len(a)-2)if a[j+1][j] and a[j+1][j][0][1]<j),-1)
        if p<0:raise ValueError('无共同最高行')
        H=a[p+1][p]
        r=0
        while p+r+1<len(a[-2])and a[-2][p+r+1]==H:r+=1
        if r<1 or not a[-1][p+r]:raise ValueError('没有早费')
        levels=tuple(w.degree(h)for h in a[-2][:p+1])
        m=len(a)-p-r-2
        if not a[-1][-1]:raise ValueError('空费')
        s=sum(int(b==H)for b in a[-1][p:p+r+1])-1
        k=levels[-1]-1 if s==r else w.degree(a[-1][p+r])-int(s<0)
        if s<0:s=r
        main=w.moved(a[-1][p+r+1],p,-p)
        extra=()
        if w.root(main)>r:
            extra=tuple(w.degree(h)for h in a[-1][p+r+2:]);m=1
        candidates=((main,extra),)
    for mu,extra in candidates:
        try:
            v=Foreign(levels,r,mu,k,s,m,extra)
            if v.at(bt)==t:return v
        except (ValueError,IndexError):pass
    raise ValueError('非指定段')


def to_bt(y):return identify(False,y).bt()
def to_y(b):return identify(True,b).y()


def dual(N=1200,seed=381):
    rng=Random(seed);out=Counter()
    for _ in range(N):
        v=sample(rng)
        try:
            assert identify(True,v.bt())==identify(False,v.y())==v
            out['self'if v.selfpaid else 'plain']+=1
        except:print(v,show_bt(v.bt()));raise
    return out



@dataclass(frozen=True)
class Edge:
    levels:tuple[int,...]
    r:int
    cap:tuple
    def __post_init__(self):
        d=self.d
        H=plus((),0,d+1)
        u=self.cap
        if not u or u[0][1]or not plus((),0,0)<u<=plus(H,self.r,0):raise ValueError('需非底的早费')
        if w.root(u)>self.r+1 or self.r<1:raise ValueError('超出实号')
        g=self.r+1
        table=tuple((H,)*i for i in range(g+1))
        if not raw.Lookup(table).available(g,u):raise ValueError('末号上不可用')
    @property
    def d(self):return self.levels[-1]-1
    @property
    def head(self):return self.levels[:-1]
    @property
    def p(self):return len(self.head)
    @property
    def g(self):return self.p+self.r+1
    def table0(self):
        H=plus((),0,self.d+1)
        t=tuple((H,)*i for i in range(self.r+2))
        L=raw.Lookup(t)
        return t+(tuple(L.floor(i,self.cap)for i in range(len(t))),)
    def table(self):return fp.at_y(self.table0(),self.head)
    def y(self):return w.decode(self.table())
    @property
    def theta(self):return raw.Lookup(self.table0()).floor(self.r+1,self.cap,True)
    @property
    def static(self):return w.root(self.theta)<=self.r
    def positive(self,n):
        return (Foreign(self.levels,self.r,self.theta,self.d,self.r,n)if self.static else
                Foreign(self.levels,self.r,self.theta,self.d,self.r,1,(w.degree(self.theta),)*(n-1)))
    def form(self):
        v=self.positive(1)
        b=v.form()[:-1]
        x=self.r+2
        L0=self.r+1
        if self.static:
            Q=bill(v.fee,L0,x)+((L0,bare),)
        else:
            k=w.degree(self.theta)
            t=v.fee[:-1]
            if t and t[-1]==(k,-1):t=t[:-1]
            Q=bill(t,L0,x)+((L0,(k,(((x,bare),),))),)
        return b+(tuple((L0,(k,()))for k in self.head)+Q,)
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()


def _edge_y(t):
    if len(t)<4:raise ValueError('列数过少')
    a=w.encode(t,check=False)
    p=next((j-1 for j in range(1,len(a)-2)if a[j+1][j] and a[j+1][j][0][1]<j),-1)
    if p<0 or not a[-1][-1]:raise ValueError('没有共同早根')
    L=tuple(w.degree(x) for x in a[-2][:p+1])
    h=w.moved(a[-1][-1],p,-p)
    z=Edge(L,len(a)-p-3,h)
    if z.y()!=t:raise ValueError('最小早费重建失败')
    return z


def _edge_b(t):
    if len(t)<4:raise ValueError('列数过少')
    f=gr.encode(t,check=False)
    L=tuple(h[0]for g,h in f[1]);r=len(f)-3
    c=f[-1][len(L)-1:]
    if not L or not c or any(b!=r+1 for b,h in c):
        raise ValueError('没有单个收尾控制')
    k,u=c[-1][1]
    words=[] if not u else [c[:-1]+((r+1,(k,())),)*n for n in (1,2)]
    if c[-1][1]==bare:words=[c[:-1]]
    for word in words:
        for code in decode_fee(L[-1]-1,r,word):
            try:
                base=Foreign(L,r,code,L[-1]-1,r)
                y=base.y()
                out=_edge_y(y[:-1]+(y[-1]+1,))
                if out.bt()==t:return out
            except (IndexError,TypeError,AssertionError,ValueError):pass
    raise ValueError('没有早价的相邻上项')


def identify(bt,t):
    t=tuple(t)
    for fn in (lambda:_foreign(bt,t),lambda:(_edge_b(t)if bt else _edge_y(t))):
        try:return fn()
        except (ValueError,IndexError,AssertionError,TypeError):pass
    raise ValueError('不在指定早位费用的端点内')


if __name__=='__main__':print(test(),dual())
