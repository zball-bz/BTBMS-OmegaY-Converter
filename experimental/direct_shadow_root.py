"""第一根自己控制末位。检查 M 标志是否足够。"""
try:
    from .direct_shadow_mix import *
except ImportError:
    from direct_shadow_mix import *
from experimental.m_open import add
from functools import lru_cache

def suffix(a,b):
    if b<=a:return ()
    return b[cn.first_gap(a,b):]

@dataclass(frozen=True)
class Root(Compact):
    i:int=0
    def __post_init__(self):
        cn._valid(self.levels)
        if not (self.D>=self.t>=1 and self.a>=1 and 1<=self.i<=self.D):raise ValueError('次数或位数不在段内')
        if not self.mu or self.mu[0][1]or self.mu[0][2]>=self.D or w.root(self.mu)>2:raise ValueError('第一根的严格低地址')
        if self.theta<raw.Lookup(self.pre).floor(1,self.mu) or self.theta>=plus((),0,self.i) or self.mu>=plus((),0,self.i):raise ValueError('首列未控制')
        if not raw.Lookup(self.pre).available(1,self.theta):raise ValueError('第二号的费不能用')
    @property
    def residual(self):return self.theta
    @property
    def power(self):return plus((),0,self.i-1)
    @property
    def X(self):return tariff(self.power,self.D-1,1,2)
    @property
    def width(self):return self.m+4
    @property
    def limit(self):return None
    def table(self):
        b=self.pre
        rates=tuple(w.moved(self.mu,2,i)for i in range(self.a))
        a=b[:2]+tuple(b[2]+rates[:i]for i in range(self.a))
        return fp.at_y(a+((plus((),0,self.i),self.theta)+rates,),self.prefix)
    def form(self):
        b=((),)+self.M(0)+(((0,self.C),),self.G(3))
        W=discount(self.W,0,3)
        for i in range(1,self.m+1):
            Z=discount(self.Z,0,3)if i==self.m else L(self.D)+K(self.d,3)+opt(self.d)
            pay=bill(W,3+i,4+i)+bill(Z,3,4+i)
            if i==self.m:pay+=bill(discount(suffix(max(self.W,self.V),self.X),0,3)+L(0),0,4+i)
            else:pay+=((3,bare),)
            b+=(pay,)
        return fp.at_bt(b,self.prefix)


def variants(D=3,M=2):
    for s in range(1,D+1):
        for t in range(1,s+1):
            for mu in rates(s):
                for h in choices(s,t):
                    if h>=plus((),0,s)or h<raw.Lookup(((),(plus((),0,s),))).floor(1,mu):continue
                    for i in range(1,s+1):
                        if max(mu,h)>=plus((),0,i):continue
                        for m in range(1,M+1):yield Root(s,t,mu,h,m,(),i)

def sample0(rng,D=4):
    d=rng.randint(1,D);t=rng.randint(1,d)
    P=tuple(sorted((rng.randint(d,d+2)for _ in range(rng.randrange(3))),reverse=True))
    mu=rng.choice(tuple(rates(d)))
    h=rng.choice(tuple(k for k in choices(d,t) if k<plus((),0,d) and k>=raw.Lookup(((),(plus((),0,d),))).floor(1,mu)))
    i=rng.choice(tuple(i for i in range(1,d+1)if max(mu,h)<plus((),0,i)))
    return Root(d,t,mu,h,rng.randint(1,4),P,i)

def anchor(v,n,cert=False):
    a=v.branch(n)
    needs=int(v.selfpaid and v.a>1)
    f=v.btstep(n+needs*(n+1)+len(v.prefix))
    pp=len(v.prefix)
    pos=tuple(i*v.width for i in range(pp))
    pos+=tuple(i*v.width+j for i in range(pp,pp+n+1+needs*(n+1))for j in (0,)+tuple(range(3,v.width)))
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
                f=write(f[:cut+1],g0,W,v.a-1,cert)
                pos=pos[:g+1]+tuple(g0+k*delta for k in range(1,v.a))+tuple(x+delta*(v.a-1)for x in pos[g+1:-3])
    return Seam(v,a,f[:pos[-1]+1],pos,marks,v)

def tests(D=3,M=2,N=130,seed=128):
    st=Counter();table={}
    for v in variants(D,M):
        try:
            y=v.y();b=v.bt()
            assert w.standard(y) and bt_standard(b)
            table[y]=b;st['new']+=1
        except:print(v,v.y(),show_bt(v.bt()));raise
    for v in cases(D,M):
        table[v.y()]=v.bt()
        if v.theta==v.Q:table[v.limit.y()]=v.limit.bt()
    a=sorted(table)
    for x,y in zip(a,a[1:]):
        if table[x]>=table[y]:raise AssertionError((x,y,show_bt(table[x]),show_bt(table[y])))
    st['all']=len(table)
    print(st,flush=True)
    rng=Random(seed)
    for _ in range(N):
        v=sample0(rng);path=[]
        try:
            for n in range(3):
                z=anchor(v,n,n==0).check(st)
                for trial in range(3):
                    x=z;path=[]
                    for j in range(26):
                        if not x.a:break
                        m=0 if len(x.a)>22 or len(x.f)>170 else rng.choice((0,0,1,1,2,3))
                        path.append(m)
                        x=x.move(m,st,j<1 and trial==0);st['steps']+=1
                        if x.a:x.check(st)
            st['rows']+=1
        except:print(v,n,path,v.y(),show_bt(v.bt()));raise
    return st

if __name__=='__main__':print(tests())


def identify(bt,t):
    f=tuple(t)
    try:
        if bt:
            from experimental.fan import letter
            z=gr.encode(f)
            j=next(i for i,(p,h)in enumerate(z[1])if h[1])
            P=tuple(h[0]for p,h in z[1][:j-1])
            D=z[1][j-1][1][0]
            T=z[1][j][1][0]+1
            tail=z[-1][len(P):-1]
            header=tuple((p,h)for p,h in tail if p>3)
            mid=tuple((p,h)for p,h in tail if p==3)
            low=tuple((p,h)for p,h in tail if not p)
            W=unmark(letter(header))
            mu,m=raw_rate(D,W)
            if w.root(mu)!=2:m=len(z)-5
            Lk=raw.Lookup(((),(plus((),0,D),)))
            if mid:
                for u in unmark(letter(mid)):W=add(W,u)
                if W[0][1]==1:theta=plus(plus((),0,D),1,W[1][0]if len(W)>1 else 0)
                else:theta=raw_rate(D,W)[0]
            else:theta=Lk.floor(1,mu)
            if low:
                for u in unmark(letter(low)):W=add(W,u)
                eta=raw_rate(D,W)[0]
            else:eta=Lk.floor(0,max(mu,theta))
            v=Root(D,T,mu,theta,m,P,w.degree(eta)+1)
        else:
            a=w.encode(f)
            j=next((i for i,h in enumerate(a[-2])if not h or h[0][1]!=i or len(h)!=2),len(a[-2]))-1
            if j<1:raise ValueError('没有两处直接号')
            P=tuple(w.degree(h)for h in a[-2][:j-1])
            z=fp.peel_y(a,P)
            v=Root(w.degree(z[1][0]),w.degree(z[2][1]),z[3][2],z[-1][1],len(z)-3,P,w.degree(z[-1][0]))
        if v.at(bt)==f:return v
    except (ValueError,IndexError,AssertionError,TypeError,StopIteration):pass
    raise ValueError('不属于第一根领取的低费用列')


def to_bt(y):return identify(False,y).bt()
def to_y(b):return identify(True,b).y()


def dual0(N=700,seed=947):
    st=Counter();rng=Random(seed)
    for k in range(N):
        v=sample0(rng,5)
        try:
            assert w.standard(v.y())and bt_standard(v.bt())
            assert identify(True,v.bt())==identify(False,v.y())==v
        except:print(v,v.y(),show_bt(v.bt()));raise
        st['rows']+=1
    return st
