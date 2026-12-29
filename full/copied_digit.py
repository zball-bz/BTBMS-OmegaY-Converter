"""从一次降末的旧地址，直接写出复制点后一个整数的 BT 表。见 copied_digit.md。"""
from __future__ import annotations
from functools import lru_cache
from dataclasses import dataclass
from full import grades as gr,weak_y as w,raw_steps as raw
from full.chain_mass import direct
from experimental.cnf_upper import _valid
from experimental.three import letter as end_letter
from experimental.fork_band import G
from experimental.fork_prefix import at_bt
from experimental.fan_drop import bill
from experimental.fan import letter
from experimental.early_global import tariff
from experimental.cooled import next_fee

B=gr.BARE

@lru_cache(maxsize=256)
def line(levels,r):
    return direct(levels,r+1)

@lru_cache(maxsize=128)
def local(D,q):
    H=w.extend((),0,D)
    return tuple((H,)*x for x in range(q+2))

def decode(words,D,q):
    """拉回一笔非空、严格低于整行的价格，也允许处于最后一位的自由延长。"""
    j=next((i for i,(_,p)in enumerate(words)if p<0),len(words))
    if not j or words[0][0]!=D-1 or any(p>=0 for _,p in words[j:]) or len(words)-j>2:
        raise ValueError("不合法的价")
    core=words[:j]
    h=w.extend((),0,D) if core[0][1] else ()
    for (_,p),(e,_) in zip(core,core[1:]):
        h=w.extend(h,p,e+1)
    over=len(words)-j==2 or len(words)>j and not words[-1][0]
    k=words[j][0] if j+int(over)<len(words) else 0
    p=core[-1][1]
    if over:
        if p!=q:raise ValueError("自由尾缺最后的投影")
        if not h or k+1<w.degree(h):
            h=w.extend(h,p,k+1)
        h=w.extend(h,q+1,words[-1][0])
    else:
        h=w.extend(h,p,k)
    if not h<w.extend((),0,D) or tariff(h,D-1,q,q+1)!=words:
        raise ValueError("反读价的首对越界")
    return h

def add(sofar,w0):
    for t in w0:
        while sofar and sofar[-1]<t:sofar=sofar[:-1]
        sofar+=(t,)
    return sofar


@dataclass(frozen=True,order=True)
class DigitRow:
    levels:tuple[int,...]
    r:int

    def __post_init__(self):
        if not isinstance(self.levels,tuple)or not self.levels:raise ValueError("需要次数串")
        _valid(self.levels)
        if not self.D or type(self.r)is not int or self.r<0:raise ValueError("末次为正，复制数非负")

    @property
    def D(self):return self.levels[-1]
    @property
    def upper(self):return line(self.levels,self.r)
    @property
    def base(self):return line((self.D,),self.r)
    @property
    def offset(self):return self.upper[-1]-self.base[-1]
    @property
    def end(self):return self.upper[-1]
    @property
    def begin(self):return self.base[-2]+2+self.offset
    @property
    def num(self):return self.base[-1]-self.base[-2]-1

    def y(self,c):
        if type(c)is not int or not self.begin<=c<=self.end:
            raise ValueError(f"末数须在 {self.begin} 至 {self.end} 内")
        return self.upper[:-1]+(c,)

    def column(self,c):
        self.y(c)
        return w.encode(self.base[:-1]+(c-self.offset,),check=False)[-1]

    def write(self,end,*,separate=False):
        q=self.r
        g=q+1
        D=self.D
        H=w.extend((),0,D)
        lookup=raw.Lookup(local(D,q))
        s=w.bad_root(end)
        h=(lookup.floor(s,end[s],True),)+end[s+1:]
        short=not separate and h[-1]>=w.extend(H,g,0)
        head=((),)+tuple(((p,(D,())),)for p in range(q))
        if not short:head+=(G(D-1,q),)
        x=len(head)
        def fee(price):return tariff(price,D-1,q,g)
        if s==g:
            v=fee(h[0])
            k=0
            if w.root(h[0])==g:
                k=w.degree(h[0])+1
                v=v[:-1]
                if v and v[-1]==(k-1,-1):v=v[:-1]
            row=bill(v,x-1,x)+((x-1,end_letter(x,k)),)
        else:
            v=()
            row=()
            for p in range(g,s-1,-1):
                u=fee(h[p-s])
                if u<=v:continue
                k=0
                while k<len(v) and v[k]==u[k]:k+=1
                row+=bill(u[k:],min(p,x-1),x)
                v=u
            row+=((s,B),)
        return at_bt(head+(row,),self.levels[:-1])

    def form(self,c):return self.write(self.column(c))
    def bt(self,c):return gr.decode(self.form(c))
    def at(self,bt,c):return self.bt(c)if bt else self.y(c)


    def _ends(self,f):
        q=self.r
        D=self.D
        g=q+1
        x=len(f)-1
        short=x==g
        lookup=raw.Lookup(local(D,q))
        def before(s,h):
            return tuple(lookup.floor(i,h)for i in range(s))+(h,)
        row=f[-1][len(self.levels)-1:]
        if len(row)<2:return
        s,z=row[-1]
        row=row[:-1]
        if z!=B or s==g:
            code=letter(row)
            if z==B:
                options=(code,)
            else:
                t=z[0]
                options=(code+((t,-1),),code+((t,-1),)*2)
            for seq in options:
                try:
                    h=decode(seq,D,q)
                    if not lookup.available(g,h)or (w.root(h)==g)!=(z!=B):continue
                    u=next_fee(h,g)
                    yield before(g,u)
                except (ValueError,IndexError):pass
        else:
            if s<0 or s>q:return
            v=()
            high=()
            rev=[]
            for i in range(g,s-1,-1):
                pay=row if short and i==g else () if short else tuple(slot for slot in row if slot[0]==i)
                if pay:
                    v=add(v,letter(pay))
                    h=decode(v,D,q)
                    if h<=high or not lookup.available(i,h):return
                    high=h
                else:
                    h=lookup.floor(i,high)
                rev.append(h)
            u=next_fee(rev[-1],s)
            yield before(s,u)+tuple(reversed(rev[:-1]))

    def read_form(self,f,*,separate=False):
        if len(f) not in (self.r+2,self.r+3) or f[0] or not f[-1]:return None
        try:
            for end in self._ends(f):
                if self.write(end,separate=separate)!=f:continue
                a=local(self.D,self.r)+(end,)
                c=w.decode(a,check=False)[-1]+self.offset
                if self.begin<=c<=self.end and self.column(c)==end:return c
        except (ValueError,IndexError,ArithmeticError,TypeError):pass
        return None

    @classmethod
    def recognize(cls,f):
        if len(f)<2 or f[0] or not f[1]:return None
        # 第一列纯字给出全部次数；若首个非纯字已经出现，则 r=0。
        v=()
        r=0
        for _,(d,body) in f[1]:
            v+=(d+int(bool(body)),)
            if body:break
        else:
            while r+1<len(f)and f[r+1]==tuple((r,(d,()))for d in v):r+=1
        if r+1>=len(f):return None
        try:u=cls(v,r)
        except ValueError:return None
        c=u.read_form(f)
        return (u,c) if c is not None else None

    @classmethod
    def read_y(cls,y):
        if len(y)<3 or y[0]!=1:return None
        a=w.encode(y,check=False)
        v=()
        for i,h in enumerate(a[-2]):
            if not h or h[0][1]!=i or len(h)!=2:break
            v+=(h[0][2],)
        if not v or not v[-1]:return None
        try:q=cls(v,len(y)-len(v)-2)
        except ValueError:return None
        c=y[-1]
        return (q,c)if q.begin<=c<=q.end and q.upper[:-1]==y[:-1] else None

    def neighbors(self,bt,t):
        if not bt:
            if t<self.y(self.begin):return None,self.begin,False
            c=self.end if t>=self.upper else t[len(self.upper)-1]
            eq=t==self.y(c)
        else:
            f=gr.encode(t,check=False)
            c=self.read_form(f)
            if c is not None:return c,None,True
            if f<self.form(self.begin):return None,self.begin,False
            lo,hi=self.begin,self.end+1
            while lo+1<hi:
                c=(lo+hi)//2
                if self.form(c)<=f:lo=c
                else:hi=c
            c=lo
            eq=False
        return c,None if eq or c==self.end else c+1,eq

    @classmethod
    def parse(cls,s):
        from experimental.coordinates import levels
        head,slash,val=s.partition("/")
        pre,sep,r=head.partition("@")
        if not slash or not sep:raise ValueError("应写 正次数串@复制数/末数，首个和末个可用 + 和 *")
        u=cls(levels(pre),int(r))
        c={"+":u.begin,"*":u.end}.get(val.strip())
        if c is None:c=int(val)
        u.y(c)
        return u,c

