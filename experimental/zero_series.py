"""同一零次直接根的整批用户。与 direct_zero 使用相同的外层接口。"""
from __future__ import annotations
try:from .direct_zero import *
except ImportError:from direct_zero import *
from experimental.fan_drop import bill
from experimental import fork_prefix as fp

@dataclass(frozen=True)
class Group:
    base:object
    t=0
    d=-1
    cap=L(0)
    r=0
    def __getattr__(self,n):return getattr(self.base,n)
    @property
    def v(self):return self
    @property
    def levels(self):return self.prefix+(self.D,0)
    def table(self):
        q=self.p
        return tuple(tuple(plus((),q,0)if h==plus((),q,1)else h for h in z)for z in self.base.table())
    def form(self):
        f=self.base.form()
        k=len(self.prefix)
        return fp.at_bt(trim(fp.peel_bt(f,self.prefix)),self.prefix)
    def bt(self):return gr.decode(self.form())
    def y(self):return w.decode(self.table())
    def btstep(self,n):return gr.step(self.form(),n)
    def branch(self,n):return raw.step(self.table(),n)
    def start(self,n):return Fixed.start(self,n)

def make(D,P=(),a0=1,hp=None,hq=None,mu=None):
    H=head(D)[1][0];Q=plus((),1,0);J=plus(H,1,0)
    if max(hp,hq,mu)>Q or max(hp,hq)<mu or hq==mu and hq>=hp:raise ValueError('末用户控制须用相邻端点')
    if hp>hq:
        if hp<=mu:raise ValueError('空根非控制位')
        v=b.Root(D,1,mu,hq,a0,P,w.degree(hp)) if mu<J else c.Pivot(D,1,mu,hq,a0,P)
    elif mu<J:v=a.Compact(D,1,mu,hq,a0,P)
    elif hq<=H:v=d.Gate(D,1,mu,raw.Lookup(head(D)).floor(1,hq,True),a0,P)
    elif mu==H:v=hot.Hot(D,1,-1,a0,P)
    else:
        j=mu[1][2]if mu[1][1]==1 else D
        v=wide.mode(D,1,-1,a0,P,j,w.degree(mu)if w.root(mu)==2 else None)
    return Group(v)

def read_y(y):
    u=w.encode(y)
    # a first zero direct slot, in the first user column.
    for k in range(len(u)-3):
        if all(u[k+2][i] and u[k+2][i][0][1]==i and len(u[k+2][i])==2 for i in range(k+2)) and not w.degree(u[k+2][-1]):break
    else:raise ValueError('没有直接零次槽')
    P=tuple(w.degree(h)for h in u[k+2][:k])
    D=w.degree(u[k+2][k]); h=fp.peel_y(u,P)
    v=make(D,P,len(h)-3,*h[-1][:3])
    if v.y()!=tuple(y):raise ValueError('不是零次用户组')
    return v

def read_bt(t):
    f=gr.encode(t,check=False);h=f[1]
    if h[-1]!=(0,bare)or len(h)<2:raise ValueError('没有直接零次槽')
    P=tuple(h0[0]for p,h0 in h[:-2]);D=h[-2][1][0]
    a0=fp.peel_bt(f,P)
    out=[()]
    for x,col in enumerate(a0[1:],1):
        if x<len(f)-1 and len(col)>1 and col[-1][1]==bare and col[-2][1]==(D,()):
            col=col[:-1]+bill(K(0,col[-1][0]),col[-1][0],x)+col[-1:]
        out.append(col)
    g=gr.decode(fp.at_bt(tuple(out),P))
    for opt0 in (hot.identify,wide.identify,d.recognize_gate,c.recognize,a.identify,b.identify):
        try:
            z=opt0(True,g)
            v=Group(z)
            if v.form()==f and v==read_y(v.y()):return v
        except (TypeError,ValueError,IndexError,AssertionError,StopIteration,AttributeError):pass
    raise ValueError('不是零次用户组')

def basecases(d0):
    Q=plus((),1,0)
    for u in list(c.variants(d0,1)):
        if u.t==1:
            yield u
            yield d.gate(u)
    for u in b.variants(d0,1):
        if u.t==1:yield u
    for u in a.cases(d0,1):
        if u.t==1 and u.theta<=Q:yield u
    for u in seam.allrows(d0,1):
        if u.t==1 and u.k==-1:yield u
    for D in range(1,d0+1):yield hot.Hot(D,1,-1)

def randoms(dmax=3,N=400,seed=321):
    rng=Random(seed);s=Counter();data=list(basecases(dmax))
    for _ in range(N):
        x=rng.choice(data);L0=Group(x).table()[-1]
        P=tuple(sorted((rng.randint(x.D,x.D+3)for _ in range(rng.randrange(3))),reverse=True))
        n=rng.randint(1,4)
        v=make(x.D,P,n,*L0[:3])
        try:
            assert w.standard(v.y())and bt_standard(v.bt())
            assert v==read_y(v.y())==read_bt(v.bt())
            y=v.start(2).check(s)
            for k in range(12):
                if not y.a:break
                j=0 if len(y.a)>22 or len(y.f)>110 else rng.choice((0,0,1,2))
                y=y.move(j,s)
                if y.a:y.check(s)
                s['steps']+=1
            s['pairs']+=1
        except:print(v,v.y(),show_bt(v.bt()));raise
    return s
if __name__=='__main__':print(randoms())

def to_bt(y):return read_y(y).bt()
def to_y(b0):return read_bt(b0).y()

def complete(d=3,m=3):
    st=Counter();ok={}
    for u in basecases(d):
        l=Group(u).table()[-1]
        for n in range(1,m+1):
            for p0 in ((),(u.D,),(u.D+1,u.D)):
                v=make(u.D,p0,n,*l[:3])
                try:
                    s,t=v.y(),v.bt()
                    assert w.standard(s)and bt_standard(t)
                    assert read_y(s)==read_bt(t)==v
                    assert s not in ok or t==ok[s]
                    ok[s]=t
                except:print(v,v.y(),show_bt(v.bt()));raise
    keys=sorted(ok)
    for i,j in zip(keys,keys[1:]):
        if ok[i]>=ok[j]:raise AssertionError((i,j,show_bt(ok[i]),show_bt(ok[j])))
    return len(keys)
