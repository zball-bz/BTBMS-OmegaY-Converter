"""相邻正次数复制点间，最后一位的完整终段。只用整数二分，见 copy_row.md。"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from .diagonal import Point
from .three import Three, mass, parameters, total
from .fork_prefix import at_bt
from full import grades as gr


@lru_cache(maxsize=256)
def terminal(levels,r):
    from full.chain_mass import direct
    return direct(levels,r+1)

@dataclass(frozen=True)
class Band:
    levels:tuple[int,...]
    copies:int

    def __post_init__(self):
        p=Point(self.levels,self.copies)
        if not p.copies or not p.levels or not p.levels[-1]:
            raise ValueError("要求正次数串及正复制数")

    @property
    def a(self):return self.levels[-1]+2
    @property
    def num(self):
        a=self.a
        return (a-2)*(a*(a+5)+self.copies*(a-1)*(a+3))//6
    @property
    def top(self):return total(self.a)-self.a+1
    @property
    def upper(self):return terminal(self.levels,self.copies)
    @property
    def begin(self):return self.upper[-1]-self.num+1
    @property
    def end(self):return self.upper[-1]

    def right(self,b):
        a=self.a
        i,j,k=parameters(a,b)
        return self.begin-1+(self.copies+1)*(b-a-1)-self.copies*(j*(j+1)//2+k)


    def slot(self,c):
        if type(c)is not int or c<self.begin or c>self.end:
            raise ValueError(f"最后一位应在 {self.begin} 至 {self.end}")
        a=self.a
        r=self.copies
        def past(j):
            return self.begin-1+(r+1)*(mass(a,j)-1)-r*(j*(j+1)//2+j)
        lo,hi=-1,a-2
        while hi>lo+1:
            j=(hi+lo)//2
            if past(j)<c:lo=j
            else:hi=j
        j=hi
        if not j:
            l,v=divmod(c-self.begin,r+1)
            return a+2+l,r-v
        k,t=divmod(c-past(j-1)-1,1+(a-j-1)*(r+1))
        b=a+mass(a,j-1)+k*(a-j)+1
        if not t:return b,0
        l,v=divmod(t-1,r+1)
        return b+1+l,r-v

    def y(self,c):
        self.slot(c)
        return self.upper[:-1]+(c,)

    def form(self,c):
        b,shift=self.slot(c)
        r=self.copies
        g=((),)+tuple(((i,(self.a-2,())),)for i in range(r))
        f=g+gr._move(Three(self.a,b).form()[1:],lambda i:i+r)
        if shift:
            if f[-1][-1]!=(r,gr.BARE) or shift>r:
                raise ArithmeticError("末裸移位超出本组")
            f=f[:-1]+(f[-1][:-1]+((r-shift,gr.BARE),),)
        return at_bt(f,self.levels[:-1])

    def bt(self,c):return gr.decode(self.form(c))

    def at(self,bt,c):return self.bt(c) if bt else self.y(c)

    def read_form(self,f):
        """精确解码，取出高段后只读一个局部列。失败返回 None。"""
        r=self.copies
        p=len(self.levels)-1
        a=self.a
        D=a-2
        if len(f) not in (r+2,r+3) or len(f[-1])<=p+1:
            return None
        row=f[-1][p:]
        h,(e,tail)=row[-1]
        shift=0
        if len(f)==r+2:
            j=D
            if tail:
                k=e+1
                i=D if k==D else D-1
            else:
                if h>r or h<0 or e:return None
                i=D
                k=row[-2][1][0]
                shift=r-h
        elif h==r+1:
            # 活动高号控制。末笔是 J_k，前一纯次如存在就是 j-1。
            k=e+int(bool(tail))
            j=row[-2][1][0]+1 if len(row)>2 else (k or 1)
            i=j-1+int(k==j)
        else:
            if h>r or h<0 or tail or e:return None
            shift=r-h
            paid=row[1:-1]
            if paid and paid[-1][0]==r:
                i=paid[-1][1][0]+1
                paid=paid[:-1]
            else:i=None
            if len(paid)==2:
                j,k=paid[0][1][0]+1,paid[1][1][0]
            elif paid and not paid[0][1][0]:j,k=1,0
            else:j=k=paid[0][1][0] if paid else 0
            if i is None:i=j+int(k==j)
        at=j-1+int(k==j)
        if not (0<=k<=j<=D and at<=i<=D) or (shift and i==at):return None
        b=a+mass(a,j-1)+1+k*(a-j)+i-at
        if not a+1<b<=self.top:return None
        c=self.right(b)-shift
        return c if self.begin<=c<=self.end and self.form(c)==f else None

    @classmethod
    def recognize(cls,f):
        """只从首列的次数和紧接着的完整列定出 Θ,r。"""
        if len(f)<3 or f[0] or not f[1]:return None
        v=tuple(h[0]for _,h in f[1])
        r=0
        while r+1<len(f) and f[r+1]==tuple((r,(k,()))for k in v):r+=1
        if not r or r+1==len(f):return None
        try:q=cls(v,r)
        except ValueError:return None
        c=q.read_form(f)
        return (q,c) if c is not None else None

    def from_form(self,t):
        exact=self.read_form(t)
        if exact is not None:return exact
        lo,hi=self.begin-1,self.end+1
        while hi>lo+1:
            c=(hi+lo)//2
            if self.form(c)<=t:lo=c
            else:hi=c
        return lo

    def neighbors(self,bt,t):
        """(左末数或空，右末数或空，是否相等)，限在本行终段上。"""
        if bt:
            f=gr.encode(t,check=False)
            c=self.from_form(f)
            eq=c>=self.begin and f==self.form(c)
        else:
            k=len(self.upper)
            if t<self.y(self.begin):return None,self.begin,False
            c=self.end if t>=self.upper else t[k-1]
            eq=t==self.y(c)


        if c<self.begin:return None,self.begin,False
        return c,None if eq or c==self.end else c+1,eq

    def match(self,bt,t):
        if bt:
            if len(t) not in (self.copies+2,self.copies+3):return None
            return self.read_form(gr.encode(t,check=False))
        elif len(t)!=len(self.levels)+self.copies+2:return None
        return t[-1] if self.begin<=t[-1]<=self.end and t[:-1]==self.upper[:-1] else None

    @classmethod
    def parse(cls,s):
        head,slash,val=s.partition("/")
        pre,sep,r=head.partition("@")
        if not slash or not sep:raise ValueError("应写 正次数串@复制数/末数，末数 * 取上端")
        from .coordinates import levels
        row=cls(levels(pre),int(r))
        c=row.end if val.strip()=="*" else int(val)
        row.slot(c)
        return row,c

