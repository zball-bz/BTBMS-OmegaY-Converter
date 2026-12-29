"""按直接本名段逐组读取。相同高度写新组，严格下降时沿用上一主点的累计费用。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from experimental.fork_series import Block,Series,gr,w,one,cn,G,B,letter
from experimental.fork_tail import level

def L(j):
    return j,-1

def K(j,p):
    return j,p

def rise(q,h):
    return q[:next((i for i,z in enumerate(q) if z<h),len(q))]+(h,)

def strip(q,h):
    return q[:next((i for i,z in enumerate(q) if z<h),len(q))]

def symbols(src,x,p):
    out=[]
    for d,b in src:
        if b<0:t=(d,())
        else:t=d,(((x,B),(b,B)),)
        out.append((p,t))
    return tuple(out)

def abstract(c,x):
    out=[]
    for q,(d,g) in c:
        if not g:out.append((d,-1))
        elif len(g)==1 and len(g[0])==2 and g[0][0]==(x,B)and g[0][1][1]==B:
            out.append((d,g[0][1][0]))
        else:raise ValueError("不是纯次或基本外名")
    return tuple(out)

def difference(known,seen):
    k=0
    while k<min(len(known),len(seen))and known[k]==seen[k]:k+=1
    if any(t>=0 for _,t in seen[k:]):raise ValueError("无来源的外名")
    return tuple(a for a,_ in seen[k:])

@dataclass(frozen=True)
class Event:
    height:int
    q:Block|None=None

    @property
    def d(self):return self.height-1

    def __post_init__(self):
        if type(self.height)is not int or self.height<0:raise ValueError("次数须非负")
        if self.q is not None:self.q.valid(self.d)

    @property
    def plain(self):return self.q is None

    def code(self):
        if self.plain:return str(self.height)
        return ",".join(map(str,(self.height,self.q.h)+self.q.tail+(self.q.r,)))

    def width(self):return 1 if self.plain else 1+self.q.m

    def column(self,p,active):
        if self.plain:return (one(p,self.height),)
        return (one(p,self.q.r+int(active)),)+self.q.q(p)

    def assemble(self,p,base,last):
        q=self.q
        if self.plain:
            if last:
                c=symbols(strip(base,L(self.height)),p+1,p)+((p,letter(p+1,self.height)),)
                # J_h 低于 K_{h−1}，需保留该旧名。
                if self.height:
                    c=symbols(strip(base,K(self.height-1,0)),p+1,p)+((p,letter(p+1,self.height)),)
                return (c,),()
            return (),rise(base,L(self.height))
        prefix=strip(base,K(self.d,p))
        cells=q.fees(self.d,p)
        a=tuple(symbols(prefix,p+1+j,c[0][0])+c for j,c in enumerate(cells))
        if last:a=a[:-1]+(a[-1]+((p,B),),)
        val=prefix+(K(self.d,p),)+tuple(map(L,level(q)))
        return a,val


@dataclass(frozen=True)
class Spine:
    steps:tuple[Event,...]

    def __post_init__(self):
        for n,(a,b)in enumerate(zip(self.steps,self.steps[1:]),2):
            if b.height>a.height:raise ValueError("各段次数应非增")
            if b.height!=a.height or a.plain:continue
            if b.plain:
                if n<len(self.steps):raise ValueError("与分组等高的纯次只能在末位")
            elif b.q>a.q or n==len(self.steps)and b.q==a.q:
                raise ValueError("同高组应非增，正号结尾须严格降低")

    @property
    def d(self):
        return next((q.d for q in self.steps if not q.plain),-1)

    def branch(self,n):
        if type(n)is not int or n<0 or not self.steps:raise ValueError("取支需要非空指令和自然数支号")
        last=self.steps[-1]
        if last.plain:
            if not n or not last.height:raise ValueError("末单数需正次数、正支号")
            return Spine(self.steps[:-1]+(Event(last.height-1),)*n)
        shortened=last.q.previous(last.d)
        return Spine(self.steps[:-1]+(last,)*n+(Event(last.height,shortened),))

    def label(self):return '/'.join(q.code()for q in self.steps)

    def table(self):
        a=[()]
        for n,e in enumerate(self.steps,1):
            p=len(a)-1
            c=a[-1]
            lasts=e.column(p,n==len(self.steps))
            if not e.plain:
                h=one(p,e.height)
                a.extend(c+(h,)+lasts[1:s+1]for s in range(e.q.m))
            a.append(c+lasts)
        return tuple(a)

    def form(self):
        f=[()]
        base=()
        for n,e in enumerate(self.steps,1):
            c,base=e.assemble(len(f)-1,base,n==len(self.steps))
            f.extend(c)
        return tuple(f)

    def y(self):return w.decode(self.table())
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt() if bt else self.y()

    @classmethod
    def parse(cls,s):
        def read(t):
            z=tuple(map(int,t.split(',')))
            if len(z)==1:return Event(z[0])
            if len(z)<3:raise ValueError("分组需要写 D,h,内串,r")
            return Event(z[0],Block(z[1],z[2:-1],z[-1]))
        return cls(tuple(read(t)for t in s.replace('，',',').split('/'))) if s.strip() else cls(())

    @classmethod
    def read_table(cls,a):
        points=[p for p in range(len(a)-1)if a[p+1][p] and a[p+1][p][0][1]==p]
        events=[]
        for p,v in zip(points,points[1:]+[len(a)-1]):
            d=w.degree(a[p+1][p])
            if v==p+1:events.append(Event(d));continue
            r=w.degree(a[v][p])-int(v==len(a)-1)
            events.append(Event(d,Block.from_q(p,r,a[v][p+1:])))
        s=cls(tuple(events))
        if s.table()!=a:raise ValueError("不满足各主点的共同付款")
        return s

    @classmethod
    def read_form(cls,f):
        t=[]
        pos=0
        base=()
        while pos+1<len(f):
            a=f[pos+1]
            if not a:raise ValueError("独立根在段内")
            last=pos+2==len(f)
            zn=a[-1][1][1]
            if last and (a[-1][1]==B or len(zn)==1 and len(zn[0])==1):
                no_crown=not any(len(b)==1 and len(b[0])==2 and b[0][1][0]==pos for _,(s,b)in a[:-1])
                if no_crown:
                    q=a[-1][1]
                    u=0 if q==B else q[0]+1
                    pure=difference(base,abstract(a[:-1],pos+1))
                    t.extend(map(Event,pure+(u,)))
                    break
            z=abstract(a,pos+1)
            k=next((i for i,(_,p)in enumerate(z)if p==pos),-1)
            if k<0:raise ValueError("新组没有引用主点")
            d=z[k][0]
            prefix=z[:k]
            t.extend(map(Event,difference(base,prefix)))
            b=None
            if not last and a[k:]==G(d,pos):
                r=f[pos+2]
                end=pos+3==len(f)
                if end:r=r[:-1]
                if len(r)>=k+1 and (not end or f[pos+2][-1]==(pos,B)):
                    try:
                        temp=Block.from_f(pos,r[k:])
                        temp.valid(d)
                        if not temp.high(d) and temp.f(d,pos)==r[k:]:b=temp
                    except ValueError:pass
            if b is None:b=Block.pure(d,pos,a[k:-1]if last else a[k:])
            e=Event(d+1,b)
            t.append(e)
            base=prefix+(K(d,pos),)+tuple(map(L,level(b)))
            pos+=b.span(d)
        s=cls(tuple(t))
        if s.form()!=f:raise ValueError("不满足各主点的共同付款")
        return s

    @classmethod
    def read(cls,bt,t):
        try:return cls.read_form(gr.encode(t,check=False))if bt else cls.read_table(w.encode(t,check=False))
        except (ValueError,IndexError):return None
