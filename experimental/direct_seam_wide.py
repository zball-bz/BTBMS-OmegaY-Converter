try:
 from .direct_seam import *
 from .global_fork_cover import write
except ImportError:
 from direct_seam import *
 from global_fork_cover import write
from experimental.cooled import next_fee
from experimental.three import letter as J0

@dataclass(frozen=True)
class Wide(Line):
 count:int=1
 def __post_init__(self):
    super().__post_init__()
    if self.h is None or self.count<1:raise ValueError('需要自付')
 @property
 def W(self):return super().W + L(self.h)*(self.count-1)
 def table(self):
    u=(self.H,self.Q)
    rates=tuple(plus(stem(self.rate),2+i,self.h)for i in range(self.count))
    a=((),(self.H,))+tuple(u+rates[:i]for i in range(self.count))
    return fp.at_y(a+((self.H,plus((),1,self.k+1))+rates,),self.prefix)
 def top(self):
    h=next_fee(self.rate,2)
    tab=((),(self.H,),(self.H,self.Q))
    A=raw.Lookup(tab)
    u=tab+(tuple(A.floor(i,h)for i in range(3)),)
    if self.rate==plus(self.H,2,self.D-1):u=tab+((self.H,self.H,self.H),)
    W=tuple((d,0 if x==1 else x)for d,x in self.W[:-self.count])
    if W[-1]==(self.h,-1):W=W[:-1]
    f=self.form()[:2]+(tuple((1,(d,()))for d in self.prefix)+bill(W,1,2)+((1,J0(2,self.h+1)),),)
    return w.decode(fp.at_y(u,self.prefix)),gr.decode(f)


def begin(v,n,cert=False):
 a=v.branch(n)
 n0=n+int(v.count>1)*(n+1)
 f=v.btstep(n0+v.p)
 pos=tuple(i*v.step_width for i in range(v.p))+tuple(range(v.p*v.step_width,len(f)))
 marks={}
 for j in range(n+1):
    q=v.p+j*(v.count+1)
    g=q+1
    fee=w.moved(w.moved(stem(v.rate),0,len(v.prefix)),v.p,j*(v.count+1))
    for k in range(v.count):marks[g+k]=(fee,q,(v.h,)*v.count)
    if v.count>1:
        anchor=pos[g];cut=pos[-2]
        W=tuple((k,())for k in v.prefix)+read(v.W[:-1],{1:pos[q]})
        delta=cut-anchor
        f=write(f[:cut+1],anchor,W,v.count-1,cert)
        pos=pos[:g+1]+tuple(anchor+s*delta for s in range(1,v.count))+tuple(x+delta*(v.count-1) for x in pos[g+1:-2])
 return Seam(v,a,f[:pos[-1]+1],pos,marks,v)

def cases(Dmax=4,N=3):
 for v in allrows(Dmax,1):
    if v.h is not None:
        for width in range(1,N+1):
            yield Wide(v.D,v.t,v.k,1,v.prefix,v.j,v.h,width)

def tests(D=3,M=3):
 st=Counter()
 for v in cases(D,M):
    try:
        assert w.standard(v.y())and bt_standard(v.bt())
        if v.k==v.t-1:
            a,b=v.top()
            assert w.standard(a)and bt_standard(b)
            assert w.step(a,v.count)==v.y(),(a,w.step(a,v.count),v.y())
            # 宿主重复支落在相应的两侧。
            assert bt_step(b,v.count-1)<=v.bt()<bt_step(b,v.count+3)
            st['top']+=1
        st['rows']+=1
    except:print(v,v.y(),show_bt(v.bt()),a,show_bt(b));raise
 return st

def works(D=2,M=3,N=4,seed=78):
 rng=Random(seed);st=Counter()
 for v in cases(D,M):
    path=[]
    for n in range(3):
        try:
            z=begin(v,n,n==0).check(st)
            for k in range(N):
                x=z;path=[]
                for _ in range(20):
                    if not x.a:break
                    m=0 if len(x.a)>21 else rng.choice((0,0,1,1,2,3))
                    path.append(m)
                    x=x.move(m,st);st['steps']+=1
                    if x.a:x.check(st)
        except:print(v,v.y(),show_bt(v.bt()),path,n);raise
    st['points']+=1
 return st
if __name__=='__main__':print(tests(),flush=True);print(works())


@dataclass(frozen=True)
class Edge:
    base: Line
    def y(self):return self.base.top()[0]
    def bt(self):return self.base.top()[1]
    def at(self,bt):return self.bt() if bt else self.y()


def mode(D,t,k,m,P,j,h):
    if h is None:return Line(D,t,k,m,P,j)
    return Wide(D,t,k,1,P,j,h,m)


def parse_y(y):
    a=w.encode(y)
    if len(a)<4:raise ValueError('列数不足')
    j0=next((i for i,h in enumerate(a[-2]) if not h or h[0][1]!=i or len(h)!=2),len(a[-2]))-1
    if j0<1:raise ValueError('没有两次直付')
    P=tuple(w.degree(h) for h in a[-2][:j0-1])
    D=w.degree(a[-2][j0-1]);t=w.degree(a[-2][j0])
    n=len(a)-j0-2
    upper=w.bad_root(a[-1])==j0+1 and n==1
    k=t-1 if upper else w.degree(a[-1][j0])-1
    h0=raw.Lookup(a).floor(j0+1,a[-1][j0+1],True)if upper else a[j0+2][j0+1]
    x=w.moved(h0,j0-1,1-j0)
    if not x or x[0]!=(0,0,D) or len(x)<3:raise ValueError('要求先用第一整价')
    j=x[1][2]if x[1][1]==1 else D
    a=mode(D,t,k,n,P,j,w.degree(x) if w.root(x)==2 else None)
    return Edge(a) if upper else a


def options(b):
    f=gr.encode(b)
    if len(f)<3 or not f[1] or not f[-1]:return
    i=next((i for i,(_,h)in enumerate(f[1])if h[1]),-1)
    if i<1:return
    P=tuple(h[0] for _,h in f[1][:i-1])
    D=f[1][i-1][1][0];t=f[1][i][1][0]+1
    tail=f[-1][len(P):]
    if len(tail)<2:return
    upper=tail[-1][0]!=0
    front=tuple(h for p,h in tail if p>0)
    if not front or not front[0][1]:return
    if upper:
        degrees=front[1:-1]
        grade=front[-1]
        if grade==bare:
            j=degrees[0][0] if degrees else 0
            yield Edge(mode(D,t,t-1,1,P,j,None))
        else:
            h=grade[0]
            j=1+(degrees[0][0] if degrees else h)
            yield Edge(mode(D,t,t-1,1,P,j,h))
        return
    after=tail[len(front)+1:-1]
    k=-1 if not after else 0 if len(after)==1 else after[1][1][0]
    s=tuple(d for d,t0 in front[1:])
    if not s or len(s)==1 and s[0]:
        yield mode(D,t,k,len(f)-2,P,s[0]if s else 0,None)
    elif not s[0]:yield mode(D,t,k,len(s),P,1,0)
    else:yield mode(D,t,k,len(s)-1,P,s[0]+1,s[-1])


def identify(bt,data):
    data=tuple(data)
    try:
        if not bt:
            v=parse_y(data)
            if v.y()==data:return v
        else:
            for v in options(data):
                if v.bt()==data:return v
    except (ValueError,TypeError,IndexError,AssertionError):pass
    raise ValueError('非第一对的后继延长列')


def to_bt(y):return identify(False,y).bt()
def to_y(b):return identify(True,b).y()


def allchecks(D=3,T=3,prefixes=True):
    st=Counter();table={}
    for u in allrows(D,1):
        for j in range(1,T+1):
            for P in ([(),(u.D,), (u.D+1,u.D)] if prefixes else [()]):
                v=mode(u.D,u.t,u.k,j,P,u.j,u.h)
                for a in ([v,Edge(v)]if j==1 and v.k==v.t-1 else[v]):
                    try:
                        y=a.y(); b=a.bt()
                        assert w.standard(y) and bt_standard(b)
                        assert identify(False,y)==identify(True,b)==a
                        assert y not in table or table[y]==b
                        table[y]=b
                        st['top' if isinstance(a,Edge)else 'body']+=1
                    except:print(a,a.y(),show_bt(a.bt()));raise
    keys=sorted(table)
    for y,z in zip(keys,keys[1:]):
        if table[y]>=table[z]:raise AssertionError((y,z,show_bt(table[y]),show_bt(table[z])))
    return st
