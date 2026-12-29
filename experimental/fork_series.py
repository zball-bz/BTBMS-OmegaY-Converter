"""把若干高孩子组首尾相接。支持不同内串、不同共同首次数和不同回到早父的次数。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from experimental.three import Three, G, B, pay, letter,gr
from experimental.fork_rows import Row, one, channel,cn,w

@dataclass(frozen=True,order=True)
class Block:
    h:int
    tail:tuple[int,...]
    r:int

    @property
    def j(self):
        return self.h+1

    @property
    def m(self):
        return max(1,len(self.tail))

    def valid(self,d):
        cn._valid(self.tail)
        if (type(self.h)is not int or type(self.r)is not int or not 0<=self.h<=self.r<=d
            or self.tail and self.tail[0]>self.h):
            raise ValueError("组要求 0≤h≤r≤d。非空尾串首项不超过 h")

    def charge(self,d,x,g,p):
        return pay(g,d,self.h,x,p)+tuple((g,(k,()))for k in self.tail)

    def f(self,d,p):
        return self.charge(d,p+2,p+1,p)+(((p,(self.r,())),)if self.r>self.h else ())

    def q(self,p):
        if self.tail:return tuple(channel(p,self.j,p+i,k)for i,k in enumerate(self.tail,1))
        return (one(p,self.h),)

    def previous(self,d):
        if self.m==1:return None
        return Block(self.h,self.tail[:-1],d)

    def high(self,d):return self.h==d and bool(self.tail)

    def span(self,d):return 1 if self.high(d) else 2

    def fees(self,d,p):
        if self.high(d):return (self.charge(d,p+1,p,p),)
        return G(d,p),self.f(d,p)

    @classmethod
    def pure(cls,d,p,c):
        u=G(d,p)[:-1]
        if c[:len(u)]!=u or len(c)<=len(u):raise ValueError("非整笔头")
        if any(a!=p or b for a,(s,b)in c[len(u):]):raise ValueError("出现额外父或内列")
        return cls(d,tuple(s for _,(s,b)in c[len(u):]),d)

    @classmethod
    def from_f(cls,p,f):
        if not f:raise ValueError("缺少回落列")
        r=f[-1][1][0] if f[-1][0]==p else None
        c=f[1:-1] if r is not None else f[1:]
        h=c[0][1][0] if c else 0
        return cls(h,tuple(x for _,(x,_)in c[int(h>0):]),h if r is None else r)

    @classmethod
    def from_q(cls,p,r,e):
        if not e:raise ValueError("缺少高孩子")
        if len(e[0])==2:return cls(w.degree(e[0]),(),r)
        if len(e[0])!=3:raise ValueError("需要一对或两对地址")
        return cls(e[0][0][2]-1,tuple(w.degree(q)for q in e),r)

@dataclass(frozen=True)
class Series:
    d:int
    blocks:tuple[Block,...]
    end:Block|None=None

    def __post_init__(self):
        if type(self.d)is not int or self.d<0:raise ValueError("档号无效")
        parts=self.blocks+(()if self.end is None else (self.end,))
        if self.end is not None and self.blocks and self.end>=self.blocks[-1]:
            raise ValueError("末组必须严格小于上一组")
        for q in parts:q.valid(self.d)
        if any(u<v for u,v in zip(parts,parts[1:])):raise ValueError("第二列费用必须按组不增")

    def table(self):
        a=[()]
        p=0
        c=()
        for q in self.blocks:
            h=one(p,self.d+1)
            Q=q.q(p)
            a.extend(c+(h,)+Q[:s]for s in range(q.m))
            c+=(one(p,q.r),)+Q
            a.append(c)
            p+=q.m+1
        h=one(p,self.d+1)
        if self.end is not None:
            q=self.end
            Q=q.q(p)
            a.extend(c+(h,)+Q[:s]for s in range(q.m))
            a.append(c+(one(p,q.r+1),)+Q)
        else:a.append(c+(h,))
        return tuple(a)

    def y(self):return w.decode(self.table())

    def form(self):
        f=[()]
        d=self.d
        old=None
        for q in self.blocks:
            old=len(f)-1
            f.extend(q.fees(d,old))
        p=len(f)-1
        if self.end is not None:
            f.extend(self.end.fees(d,p))
            f[-1]+=((p,B),)
        else:
            x=p+1
            f.append((pay(p,d,0,x,old) if p else ())+((p,letter(x,d+1)),))
        return tuple(f)

    def bt(self):return gr.decode(self.form())

    def at(self,bt):return self.bt()if bt else self.y()

    def branch(self,n):
        if type(n)is not int or n<0 or self.end is None:raise ValueError("应以完整分叉收尾")
        return Series(self.d,self.blocks+(self.end,)*n,self.end.previous(self.d))

    @classmethod
    def from_three(cls,v:Three):
        name,i,j,k=v.spec()
        if name not in ('single','paired'):raise ValueError("需要在第 0 号处作宽二复制的三位词")
        return cls(v.d,(),Block(j,(),i-1) if name=='single' else Block(j-1,(k,),i-1))

    @classmethod
    def from_row(cls,v:Row):
        if not v.plus:raise ValueError("需要正号串")
        return cls(v.d,(),Block(v.h,v.inner,v.r))

    @classmethod
    def read_table(cls,a,d):
        if len(a)<2:raise ValueError("列数不足")
        q=[]
        prev=None
        n=len(a)-1
        for k in range(n):
            if a[k+1][k]==one(k,d+1):
                if prev is not None:q.append(Block.from_q(prev,w.degree(a[k][prev]),a[k][prev+1:]))
                prev=k
        if prev is None:raise ValueError("没有高列")
        end=None if prev+1==n else Block.from_q(prev,w.degree(a[-1][prev])-1,a[-1][prev+1:])
        z=cls(d,tuple(q),end)
        if z.table()!=a:raise ValueError("高孩子组未对齐")
        return z

    @classmethod
    def read_form(cls,f):
        if len(f)<2 or not f[1]:raise ValueError("未见第一笔")
        d=f[1][0][1][0]
        blocks=[]
        end=None
        p=0
        n=len(f)-1
        while p<n:
            c=f[p+1]
            if p+1==n:
                if c and c[-1]==(p,B):end=Block.pure(d,p,c[:-1])
                break
            if c==G(d,p) and f[p+2] and f[p+2][0]==pay(p+1,d,0,p+2,p)[0]:
                last=f[p+2]
                if p+2==n and last[-1]==(p,B):
                    end=Block.from_f(p,last[:-1])
                    break
                if p+2==n and last[-1]==(p+1,letter(p+2,d+1)):
                    blocks.append(Block(d,(0,),d))
                    break
                blocks.append(Block.from_f(p,last))
                p+=2
            else:
                blocks.append(Block.pure(d,p,c))
                p+=1
        z=cls(d,tuple(blocks),end)
        if z.form()!=f:raise ValueError("末两列不匹配")
        return z

    @classmethod
    def read(cls,bt,t):
        return cls.read_form(gr.encode(t,check=False))if bt else cls.read_table(w.encode(t,check=False),t[1]-3)

    def label(self):
        def text(q):
            return ",".join(map(str,(q.h,)+q.tail+(q.r,)))
        return str(self.d)+"/"+"/".join([*(text(q)for q in self.blocks),text(self.end)+"+"if self.end else "*"])

    @classmethod
    def parse(cls,s):
        d,*parts=s.replace("，",",").replace(" ","").split("/")
        if not parts or not(parts[-1].endswith("+") or parts[-1]=="*"):
            raise ValueError("以带 + 的最后一行或 * 结束")
        def q(t):
            h,*tail,r=map(int,t.removesuffix("+").split(","))
            return Block(h,tuple(tail),r)
        return cls(int(d),tuple(map(q,parts[:-1])),q(parts[-1])if parts[-1]!="*"else None)
