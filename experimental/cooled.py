"""主列族末位付款，主点以后的控制不再收到本号首价。"""
from dataclasses import dataclass
from full import weak_y as w,raw_steps as raw,grades as gr
from low.native_bt import bt_step,show_bt
from full.embedding import bt_standard
from experimental.fan import prefix,plus,bare,K,L,opt
from experimental.fan_drop import bill
from experimental import fork_prefix as fp
try:
    from .early_global import Foreign,tariff,decode_fee
    from .global_fork_cover import Frame,align
    from .early_global_checks import inspect
except ImportError:
    from early_global import Foreign,tariff,decode_fee
    from global_fork_cover import Frame,align
    from early_global_checks import inspect

@dataclass(frozen=True)
class Thaw:
    levels:tuple[int,...]
    r:int
    end:tuple
    @property
    def d(self):return self.levels[-1]-1
    @property
    def p(self):return len(self.levels)-1
    @property
    def q(self):return self.p+self.r
    @property
    def H(self):return plus((),self.p,self.d+1)
    @property
    def v(self):return self
    @property
    def m(self):return 1
    @property
    def head(self):return self.levels[:-1]
    @property
    def step_width(self):return self.r+2-self.stop
    @property
    def D(self):return self.d+1,()
    @property
    def cap(self):return K(self.d,0)+opt(self.d)+L(0)
    @property
    def stop(self):return w.bad_root(self.end)
    @property
    def mu(self):return self.end[-1]
    @property
    def basic(self):return Foreign(self.levels,self.r,self.mu,self.d,self.r)
    @property
    def H0(self):return plus((),0,self.d+1)
    def label(self):return repr(self)
    def table0(self):return tuple((self.H0,)*i for i in range(self.r+2))+(self.end,)
    def table(self):return fp.at_y(self.table0(),self.head)
    def east(self):return raw.step(self.table0(),1)[self.r+2][self.stop:]
    @property
    def fees(self):return tuple(tariff(h,self.d,self.r,self.r+1) if h else () for h in self.east())
    def last(self):
        prev=()
        col=()
        for j,b in reversed(list(enumerate(self.fees,self.stop))):
            if b<=prev:continue
            k=0
            while k<min(len(b),len(prev))and b[k]==prev[k]:k+=1
            col+=bill(b[k:],j,self.r+2)
            prev=b
        return col+((self.stop,bare),)
    def form(self):
        b=self.basic.form()[:-1]
        return b+(tuple((self.r+1,(k,()))for k in self.head)+self.last(),)
    def branch(self,n):return gr.step(self.form(),n)
    def y(self):return w.decode(self.table())
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()
    def marks(self,n):
        if w.root(self.mu)<=self.r:return {}
        return {self.q+1+i*self.step_width:(w.moved(w.moved(prefix(self.mu),0,self.p),self.p+self.stop,i*self.step_width),self.q+i*self.step_width,(w.degree(self.mu),))for i in range(n+1)}
    def start(self,n,cert=False):
        a=raw.step(self.table(),n)
        f=self.branch(n+int(bool(self.head)))
        f,pos=align(self,f,len(a)-self.p,cert)
        return Frame(self,a,f,pos,self.marks(n),self)

def case(d,r,j,P=()):
    H=plus((),0,d+1)
    y=w.decode(tuple((H,)*i for i in range(r+2)))
    a=w.encode(y+(j,),check=False)
    return Thaw(P+(d+1,),r,a[-1])

def next_fee(h,s):
    """共同高首段的 s 上，严格高于 h 的第一枚可用地址。"""
    p=w.root(h);j=w.degree(h)
    if not h:return plus((),0,0)
    if p>s:raise ValueError('尾地址越位')
    v=prefix(h)
    if v and j+1==w.degree(v):
        return plus(v,p+1,0)if p<s else v
    upper=plus(v,p,j+1)
    return plus(upper,p+1,0) if p<s else upper


def valid(v):
    if v.r<1 or not v.levels or v.d<0 or len(v.end)!=v.r+2 or v.stop<0 or v.stop>v.r:return False
    if not v.mu or v.mu>=plus(v.H0,v.r,0):return False
    if v.east()[-2]>=plus(v.H0,v.r,0):return False
    if not all(v.east()):return False
    try:
        return w.encode(v.y())==v.table() and gr.encode(v.bt())==v.form()
    except (TypeError,ValueError,IndexError,AssertionError):return False


def identify(bt,t):
    from experimental.fan import letter
    from experimental.m_open import add
    t=tuple(t)
    if len(t)<4:raise ValueError('列数不足')
    if not bt:
        a=w.encode(t)
        p=next((j-1 for j in range(1,len(a)-2)if a[j+1][j] and a[j+1][j][0][1]<j),-1)
        if p<0:raise ValueError('没有完整高首段')
        lev=tuple(w.degree(h)for h in a[-2][:p+1])
        v=Thaw(lev,len(t)-p-3,fp.peel_y(a,lev[:-1])[-1])
        if valid(v) and v.y()==t:return v
        raise ValueError('不在冷列段')
    f=gr.encode(t)
    if not f[1]or not f[-1]or f[-1][-1][1]!=bare:raise ValueError('没有重置父')
    lev=tuple(h[0]for b,h in f[1])
    d=lev[-1]-1;r=len(f)-3;s=f[-1][-1][0]
    if d<0 or s>r:raise ValueError('不在指定列形')
    H=plus((),0,d+1)
    t0=tuple((H,)*i for i in range(r+2))
    Lk=raw.Lookup(t0)
    price=()
    suffix=()
    maximum=()
    c=f[-1][len(lev)-1:-1]
    for i in range(r+1,s-1,-1):
        u=tuple((b,h)for b,h in c if b==i)
        if u:
            for x in letter(u):price=add(price,x)
            options=[h for h in decode_fee(d,r,bill(price,0,r+2))
                       if w.root(h)<=i and Lk.available(i,h)and h>maximum and h<plus(H,r,0)]
            if len(options)!=1:raise ValueError('费用未还原出唯一地址')
            y=options[0]
            maximum=y
        else:y=Lk.floor(i,maximum)
        suffix=(y,)+suffix
    h=next_fee(suffix[0],s)
    v=Thaw(lev,r,tuple(Lk.floor(i,h)for i in range(s))+(h,)+suffix[1:])
    if valid(v)and v.bt()==t:return v
    raise ValueError('重建不一致')


def to_y(b):return identify(True,b).y()
def to_bt(y):return identify(False,y).bt()


if __name__=="__main__":
    for i in range(18,59):
        z=case(1,1,i)
        if valid(z):
            a=z.y()
            b=to_bt(a)
            assert to_y(b)==a
            print(i,show_bt(b))
