"""根上顺排的独立分叉组。允许再向根写下降的单值叶。"""
from __future__ import annotations
from dataclasses import dataclass
from experimental.fork_series import Series,Block,gr,w,cn,letter,one,B,G
from experimental.fork_rows_cover import o


def attach(a,p,d,blocks):
    for q in blocks:
        j=len(a)
        pre=a[p]+(one(p,d+1),)+((),)*(j-p-1)
        b=tuple(w.moved(h,p+1,j-p-1)for h in q.q(p))
        for k in range(q.m):a.append(pre+b[:k])
        a.append(a[p]+(one(p,q.r+1),)+((),)*(j-p-1)+b)


def charges(d,p,x,q,full=True):
    # p 为母点，x 是首个实际高位置。
    cs=q.fees(d,p)
    out=gr._move(cs,lambda z:p if z==p else z+x-p-1)
    if full:out=out[:-1]+(out[-1]+((p,B),),)
    return out


def append(f,p,d,blocks):
    for q in blocks:f.extend(charges(d,p,len(f),q))


@dataclass(frozen=True)
class Forest:
    d:int
    blocks:tuple[Block,...]
    leaves:tuple[int,...]=()

    def __post_init__(self):
        Series(self.d,self.blocks)
        if not self.blocks:raise ValueError('至少一个分叉组')
        cn._valid((self.d+1,)+self.leaves)
        if any(h<=0 for h in self.leaves):raise ValueError('根叶须取正次数')

    def table(self):
        a=[()]
        attach(a,0,self.d,self.blocks)
        for e in self.leaves:a.append((one(0,e),)+((),)*(len(a)-1))
        return tuple(a)

    def form(self):
        f=[()]
        append(f,0,self.d,self.blocks)
        for e in self.leaves:f.append(((0,letter(len(f),e)),))
        return tuple(f)

    def y(self):return w.decode(self.table())
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()

    def label(self):
        main=Series(self.d,self.blocks).label()[:-2]
        return main+('@'+','.join(map(str,self.leaves))if self.leaves else '')

    @classmethod
    def parse(cls,s):
        main,sep,t=s.replace('，',',').partition('@')
        a=Series.parse(main+'/*')
        return cls(a.d,a.blocks,tuple(map(int,t.split(',')))if sep else ())

    @classmethod
    def read_table(cls,a):
        if len(a)<3 or not a[1] or not a[1][0]:return None
        d=w.degree(a[1][0])-1
        cuts=[i for i,c in enumerate(a)if i and not any(c[1:])]+[len(a)]
        blocks=[]
        leaves=[]
        for g,u in zip(cuts,cuts[1:]):
            if not a[g][0]:return None
            if u==g+1:
                leaves.append(w.degree(a[g][0]))
                continue
            c=a[u-1]
            if leaves or not c[0]or not all(c[g:]):return None
            blocks.append(Block.from_q(0,w.degree(c[0])-1,c[g:]))
        try:v=cls(d,tuple(blocks),tuple(leaves))
        except ValueError:return None
        return v if a==v.table()else None

    @classmethod
    def read_form(cls,f):
        if len(f)<2 or not f[1]:return None
        d=f[1][0][1][0]
        blocks=[]
        leaves=[]
        cuts=[i for i,c in enumerate(f)if c and c[0][0]==0]+[len(f)]
        for g,u in zip(cuts,cuts[1:]):
            if u==g+1 and len(f[g])==1:
                leaves.append(f[g][0][1][0]+1)
                continue
            if leaves or not f[u-1]or f[u-1][-1]!=(0,B):return None
            c=gr._move((f[u-1][:-1],),lambda i:i-g+1 if i>=g else i)[0]
            if u==g+1:q=Block.pure(d,0,c)
            elif u==g+2:q=Block.from_f(0,c)
            else:return None
            blocks.append(q)
        try:v=cls(d,tuple(blocks),tuple(leaves))
        except ValueError:return None
        return v if f==v.form()else None

    @classmethod
    def read(cls,bt,t):
        try:return cls.read_form(gr.encode(t,check=False))if bt else cls.read_table(w.encode(t,check=False))
        except (ValueError,IndexError):return None


@dataclass(frozen=True)
class Exit:
    source:Forest

    def __post_init__(self):
        parts=self.source.leaves or self.source.blocks
        if len(parts)>1 and parts[-1]==parts[-2]:
            raise ValueError("末两块相同，不能只在最后一块增加子列")

    @property
    def d(self):return self.source.d

    def repeat(self,n):
        v=self.source
        if v.leaves:return Forest(v.d,v.blocks,v.leaves+v.leaves[-1:]*n)
        return Forest(v.d,v.blocks+v.blocks[-1:]*n)

    def table(self):
        v=self.source
        t=v.table()
        g=len(t)-1 if v.leaves else len(t)-1-v.blocks[-1].m
        return t+((one(0,0),)+((),)*(g-1)+(one(0,0),)+((),)*(len(t)-g-1),)

    def form(self):
        v=self.source
        f=v.form()
        g=len(f)-1 if v.leaves else len(f)-v.blocks[-1].span(v.d)
        return f+(((g,B),),)

    def y(self):
        v=self.source
        c=v.leaves[-1]+3 if v.leaves else v.d+4
        return v.y()+(c,)
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()
    def label(self):return self.source.label()+'*'

    @classmethod
    def read_form(cls,f):
        if len(f)<3 or len(f[-1])!=1 or f[-1][0][1]!=B:return None
        v=Forest.read_form(f[:-1])
        if v is None:return None
        q=cls(v)
        return q if q.form()==f else None
    @classmethod
    def read_table(cls,t):
        if len(t)<4 or not t[-1][0]or sum(map(bool,t[-1]))!=2:return None
        v=Forest.read_table(t[:-1])
        if v is None:return None
        q=cls(v)
        return q if q.table()==t else None

