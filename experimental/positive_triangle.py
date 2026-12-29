"""严格递增的标准 ω-Y。依次给各位置定价、向左补余、投影。研究中的双向公式。

这里检查字面标准性和候选像。一般长度的两向秩界还在研究。
"""
from __future__ import annotations
from functools import lru_cache
from full import grades as gr,raw_steps as raw,weak_y as w
from full.embedding import bt_standard
from .three import B,letter
from .fan import K,L,opt,prefix
from .fan_drop import bill,suffix
from .terminal_path import first,project


def move_row(c,x,y):
    """改变一列的实际宿主号，不动早号。"""
    return gr._move((c,),lambda i:i if i<x else i+y-x)[0]

def record(c,W,P,b,x):
    if P<=W:return c,W
    return c+bill(suffix(W,P),b,x),P

def discounted(W,j,x,t):
    while W and W[-1]==(t,-1):W=W[:-1]
    return bill(W,j,x)+((j,letter(x,t+1)),)

def lift(f,trace=None):
    """在原号上，从右向左补足换父后必须出现的真实余串。"""
    f=list(f)
    for x in range(len(f)-1,1,-1):
        col=f[x]
        for k in reversed(range(len(col)-1)):
            u=col[k][0]
            dest=col[k+1][0]
            if u==dest:continue
            query=col[:k+1]
            while True:
                rem=gr.rest(f[u],u,query,x)
                if not rem or rem[0][0]<=dest:break
                u=rem[0][0]
            want=move_row(col[k+1:],x,u)
            if rem<want:
                if trace is not None:trace.append(("restore",x,k,u,rem,want))
                f[u]=f[u][:len(f[u])-len(rem)]+want
    return tuple(f)

def settle(f,trace=None):
    """只保留到最后一列新迫使改变的最早旧列，先前已有的要求照付。"""
    g=lift(f,trace)
    if len(f)<=2 or f[-1][0][0]==f[-1][-1][0]:
        return g
    before=lift(f[:-1])
    for j,(old,new) in enumerate(zip(before,g)):
        if old!=new:
            if trace is not None:trace.append(("settle",len(f)-1,j))
            return g[:j+1]
    return g

def reduce(f,trace=None):
    """比较真实恢复，不允许把同一实号在投影前后的高低当成相同。"""
    out=f[-1:]
    for i in reversed(range(len(f)-2)):
        c=f[i+1]
        head=tuple(t for t in c if t[0]==i)
        rest=move_row(gr.rest(f[i],i,head,i+1),i,i+1)
        slide=move_row(head,i,i+1)
        if head+rest!=c or gr.strength(slide,i+2)>=first(out[0],i+2):
            out=(c,)+out
            continue
        p,hit,kind=project(out,i,first(c,i+1))
        if trace is not None:trace.append(("project",i,len(p),hit,kind))
        if hit:
            n=len(p)
            out=p+gr._move((c,)+out,lambda j,i=i,n=n:j if j<=i else j+n)
        else:out=p
    return f[:1]+out

class Triangle:
    """A 为已经检查的正地址表。最后一列单独处理。"""
    def __init__(self,A):
        if len(A)<2 or any(not all(c)for c in A):raise ValueError("要求至少两位且各格非底")
        self.a=A
        self.m=m=len(A)-2
        lookup=raw.Lookup(A)
        peak=self.peak=tuple(w.peak(c)for c in A)
        roots=self.roots=tuple(w.bad_root(c)for c in A)
        self.pred=tuple(lookup.floor(r,c[r],True)if r>=0 else ()for r,c in zip(roots,A))
        self.threshold=tuple(max((p,)+c[r+1:])for r,c,p in zip(roots,A,self.pred))
        self.joint=tuple(c[:-1]==A[i]for i,c in enumerate(A[1:]))
        self.s=roots[-1]
        self.tip=self.s==m and not self.pred[-1]
        rates=tuple(c[-1]for c in A[1:])
        if self.s==m and not self.tip:rates=rates[:-1]+(self.pred[-1],)
        self.rates=rates
        self.lead={}
        for i,h in enumerate(rates):
            if w.root(h)!=i:continue
            R=max((min(lookup.floor(t,h),b)for t,b in enumerate(A[i])),default=())
            e=w.degree(h)
            W=self.price(R)
            self.lead[i]=(prefix(h),tuple(c for c in W if c>=(e,-1)),e)
        self.fees=tuple(self.price(r)for r in rates)
        ceilings=[()]
        for i in range(1,m+1):
            h=rates[i]
            z=peak[i]
            if h>=z or w.degree(z)==0:cap=self.price(z)
            elif h>self.threshold[i]:
                cap=self.fees[i]+(L(0)if self.joint[i] and not(i==m and self.s==m)else ())
            else:cap=self.price(self.threshold[i])+L(0)
            ceilings.append(cap)
        for i in reversed(range(1,m)):
            if peak[i]==peak[i+1] and roots[i]==roots[i+1] and self.joint[i]:
                ceilings[i]=max(ceilings[i],ceilings[i+1])
        self.ceilings=tuple(ceilings)
        self.fold=self.threshold[m]<rates[m]<peak[m]

    def price(self,h):
        if not h:return ()
        W=()
        part=()
        bound=0
        for _,u,j in h[:-1]:
            if u in self.lead and self.lead[u][0]==part:
                _,W,bound=self.lead[u]
            elif not part:raise ValueError("未取得相应的起始次数")
            if j>bound:raise ValueError("本位实价超过允许次数")
            if j<bound:W+=K(bound-1,u)
            eq=j==bound
            bound=j
            part=w.extend(part,u,j)
        return W+(L(bound)if eq else opt(bound))

    def slot(self,x):
        row=()
        W=()
        for i in reversed(range(x)):
            h=self.a[x][i]
            P=self.ceilings[x] if h==self.peak[x] else self.price(h)
            row,W=record(row,W,P,i,x)
        return row

    def last(self,f,fold=True):
        m=self.m;s=self.s
        r=self.rates[m]
        if fold and self.fold:
            p=self.roots[m]
            x=m
            while (x>1 and self.peak[x-1]==self.peak[x] and
                   self.roots[x-1]==self.roots[x] and self.joint[x-1]):
                x-=1
            row=f[x] if self.ceilings[x]==self.fees[m] else f[x][:-1]
            f=f[:x]
            if s==m:
                h=w.degree(r)
                while row and row[-1]==(p,(h,())):row=row[:-1]
                return f+(row+((p,letter(x,h+1)),),)
            W=self.fees[m]
            stop=p
        elif s==m and w.root(r)==m:
            return f+(discounted(self.fees[m],m,m+1,w.degree(r)),)
        else:
            row=();W=()
            x=m+1
            stop=m+1
        for j in reversed(range(s,stop)):
            P=self.price(self.pred[-1]if j==s else self.a[-1][j])
            row,W=record(row,W,P,j,x)
        return f+(row+((s,B),),)

    def plain(self,fold=True):
        return self.last(((),)+tuple(self.slot(j)for j in range(1,self.m+1)),fold)
    def expose(self):
        if not self.tip:return self.plain()
        if self.m==0:return (),((0,B),)
        if not w.degree(self.peak[-2]):return self.plain()
        prev=Triangle(self.a[:-1])
        if prev.tip:return self.plain()
        f=prev.plain(fold=prev.s==prev.m)
        if prev.fold and prev.s==prev.m:
            j=len(f)-1
            f+=(discounted(prev.fees[-1],j,j+1,w.degree(prev.rates[-1])),)
        return f+(((len(f)-1,B),),)

    def form(self,trace=None):
        return reduce(settle(self.expose(),trace),trace)
    def y(self):return w.decode(self.a,check=False)
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt() if bt else self.y()

    @classmethod
    def from_y(cls,y,*,check=True):return cls(w.encode(tuple(y),check=check))
    @classmethod
    def from_form(cls,f,limit=None):
        if len(f)<2 or f[0] or not f[1]:return None
        d,h=f[1][0][1]
        y=(1,d+2+int(bool(h)))
        if limit is None:limit=atom_count(f)
        while len(y)<=limit:
            curr=cls.from_y(y,check=False)
            v=curr.form()
            if v==f:return curr
            if v>f:return None
            a=lower=y[-1]
            b=maximum(y)+1
            while a+1<b:
                j=(a+b)//2
                if cls.from_y(y+(j,),check=False).form()<=f:a=j
                else:b=j
            if a==lower:return None
            y+=(a,)
        return None
    @classmethod
    def read(cls,bt,t,*,check=True,limit=None):
        if not bt:return cls.from_y(t,check=check)
        return cls.from_form(gr.encode(t,check=check),limit)

def atom_count(f):
    """恢复后的原子数，作为反读搜索的默认有限上限。"""
    return sum(sum(1+2*d+atom_count(t)for _,(d,t)in c)if c else 1 for c in f)

@lru_cache(maxsize=4096)
def maximum(y):
    """给定一个标准前缀，返回下一位的最大整数。"""
    if len(y)<2:raise ValueError("该前缀的下一位没有有限上界")
    t,profiles=w.packed(y+(1,),False)
    for i in range(1,len(y)):
        if i>1:
            j=a+1+(i-a-1)%width
            expected=w._copy(profiles,t,t[j],a,i-j)
            if t[i]==expected:continue
        a=w.bad_root(w._read(profiles[:i],y[i]+1))
        width=i-a
    j=a+1+(len(y)-a-1)%width
    row=w._copy(profiles,t,t[j],a,len(y)-j)
    return w._save(profiles,row)

def translate(t,bt=False,*,limit=None):
    """字面双向核验。一般正三角尚未证明等秩。"""
    t=tuple(t)
    if not t:return ()
    if t==(((),)if bt else (1,)):return (1,)if bt else ((),)
    term=Triangle.read(bt,t,limit=limit)
    if term is None:raise ValueError("未在给定的反读范围内找到递增词")
    y,b=term.y(),term.bt()
    if (b if bt else y)!=t or not (bt_standard(b) and w.standard(y)):
        raise ValueError("未通过两端原生标准性或回读")
    if not bt:
        z=Triangle.from_form(term.form(),limit)
        if z is None or z.y()!=y:raise ValueError("暂未能反向重建该项")
    return y if bt else b
