"""全档首组，末双对反复出现在后来位置，允许随后附较低各组。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations_with_replacement
from full import grades as gr, weak_y as w
from experimental.three import pay, B as bare
try:
    from experimental.mixed_fork import Part,Mix,one,two,points as mix
except ModuleNotFoundError:
    from mixed_fork import Part,Mix,one,two,points as mix


@dataclass(frozen=True)
class Crest:
    d:int
    top:tuple[int,...]
    n:int|None=None
    low:tuple[Part,...]=()

    def __post_init__(self):
        if type(self.d)is not int or self.d<0 or not self.top:
            raise ValueError("主次数为自然数，最高组为非空串")
        if self.n is not None and (type(self.n)is not int or self.n<0):
            raise ValueError("重复数须非负")
        if any(type(u)is not int or u<0 or u>v for v,u in zip((self.d,)+self.top,self.top)):
            raise ValueError("输入需要弱降串，首项不超过主次数")
        if self.low:
            if self.n is None:raise ValueError("负末零母项不另接组")
            Mix(self.d,self.low,self.d)

    @property
    def parts(self):
        return (Part(self.d,self.top),)+(Part(self.d),)*(self.n or 0)+self.low

    @property
    def m(self):
        if self.n is None:raise ValueError("须先取正支")
        return len(self.parts) if self.n or self.low else 0

    @property
    def width(self):return sum(x.width for x in self.parts)

    @property
    def r(self):return self.d

    def layout(self,p):
        out=[]
        for i,k in enumerate(self.top,1):
            out.append(two(p,self.d,p+i,k))
        out.extend((out[-1],)*(self.n or 0))
        if self.n is None:
            out.append(two(p,self.d,p+len(self.top)+1,0))
        for z in self.low:
            if not z.tail:out.append(one(p,z.h))
            else:
                for k in z.tail:out.append(two(p,z.h,p+len(out)+1,k))
        return tuple(out)

    def table(self):
        b=(one(0,self.d+1),)+self.layout(0)
        return tuple(b[:j]for j in range(len(b)))+((one(0,self.d+int(self.n is not None)),)+b[1:],)

    @lru_cache(maxsize=2048)
    def y(self):return w.decode(self.table())

    def v(self,p,g):
        return pay(g,self.d,self.d,g+1,p)+tuple((g,(k,()))for k in self.top)

    def fee(self,p,s):
        if s<=1+(self.n or 0):return self.v(p,p+s)
        return Mix.fee(self,p,s)

    @lru_cache(maxsize=2048)
    def rows(self,p=0):
        cols=[self.v(p,p)+((p,bare),)]
        if self.n is None:
            cols.append(self.v(p,p+1)+((p+1,bare),))
        else:
            for s in range(1,self.m+1):
                g=p+s
                c=self.fee(p,s)
                tail=gr.rest(cols[-1],g,c,g+1)
                cols.append(c+gr._move((tail,),lambda t:t+int(t>=g))[0])
        return tuple(cols)

    def form(self):return ((),)+self.rows()
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt()if bt else self.y()

    def branch(self,k):
        if self.n is not None or k<0:raise ValueError("只对负末零母项使用")
        return Crest(self.d,self.top,k)

    def raw(self,k):
        if self.n is not None or k<0:raise ValueError("需负末零母项")
        p=0
        return ((),self.rows()[0])+tuple(self.v(p,g)+((p,bare),)for g in range(1,k+1))

    def code(self,k):
        if self.n is None or not self.m:raise ValueError("需要有重复位置或低组的正号项")
        return Mix.code(self,k)

    @classmethod
    def read_table(cls,a):
        if len(a)<3 or any(not x for x in a[-1]):return None
        d=w.degree(a[1][0])-1
        c=a[-1]
        head=[];i=1
        while i<len(c) and len(c[i])==3 and c[i][0]==(0,0,d+1)and c[i][1][1]==i:
            head.append(w.degree(c[i]))
            i+=1
        if not head:return None
        if w.degree(c[0])==d:
            if i!=len(c)or head[-1]or len(head)<2:return None
            v=cls(d,tuple(head[:-1]))
            return v if v.table()==a else None
        n=0
        while i<len(c)and c[i]==c[i-1]:n+=1;i+=1
        low=[]
        while i<len(c):
            h=c[i]
            if len(h)==2:
                low.append(Part(w.degree(h)));i+=1
            elif len(h)==3:
                j=i+1
                while j<len(c)and len(c[j])==3 and c[j][0]==h[0]:j+=1
                low.append(Part(h[0][2]-1,tuple(w.degree(t)for t in c[i:j])))
                i=j
            else:return None
        try:v=cls(d,tuple(head),n,tuple(low))
        except ValueError:return None
        return v if v.table()==a else None

    @classmethod
    def read_form(cls,f):
        if len(f)<2 or f[0] or not f[1]:return None
        d=f[1][0][1][0]
        top=tuple(u for _,(u,_)in f[1][1+int(d>0):-1])
        if not top:return None
        v=cls(d,top)
        if f==v.form():return v
        i=1
        while i+1<len(f) and f[i+1]==v.v(0,i)+((0,bare),):i+=1
        low=[]
        for g in range(i,len(f)-1):
            words=[h for a,h in f[g+1][1:] if a==g]
            if not words:low.append(Part(0));continue
            h,u=words[0]
            low.append(Part(h,tuple(t for t,_ in words[int(bool(u))+int(h>0):])))
        try:v=cls(d,top,i-2 if i>1 else 0,tuple(low))
        except ValueError:return None
        return v if v.form()==f else None

    @classmethod
    def read(cls,bt,t):
        try:return cls.read_form(gr.encode(t,check=False)) if bt else cls.read_table(w.encode(t,check=False))
        except (IndexError,ValueError):return None

    def label(self):
        def line(a):return ','.join(map(str,a))
        return '/'.join((str(self.d),line(self.top),'-'if self.n is None else str(self.n),
                         *(line((z.h,)+z.tail)for z in self.low)))

    @classmethod
    def parse(cls,s):
        d,t,n,*rest=s.strip().replace('，',',').split('/')
        def row(t):return tuple(map(int,t.split(',')))
        return cls(int(d),row(t),None if n=='-'else int(n),tuple(Part(row(x)[0],row(x)[1:])for x in rest))


def convert(bt,t):
    v=Crest.read(bt,t)
    if v is None:raise ValueError("不在本族端点")
    return v.at(not bt)


def points(D=2,L=2,M=2,N=2):
    for d in range(D+1):
        tails=[()]+[v.parts for v in mix(d,L,M) if v.d==v.r==d]
        for b in range(1,L+1):
            for top in combinations_with_replacement(range(d,-1,-1),b):
                for n in range(N+1):
                    for z in tails:
                        if n or z:yield Crest(d,top,n,z)


def run(D=2,L=2,M=2,N=2):
    from low.native_bt import bt_step
    from full.embedding import bt_standard
    from full.raw_steps import step
    seen={}
    inputs=set(points(D,L,M,N))
    inputs|={Crest(v.d,v.top)for v in tuple(inputs)}
    inputs|={Crest(v.d,v.top,0)for v in tuple(inputs)}
    for v in sorted(inputs,key=lambda t:t.label()):
        y,b=v.y(),v.bt()
        assert w.standard(y)and bt_standard(b),(v,y,b)
        assert v==Crest.read(True,b)==Crest.read(False,y)==Crest.parse(v.label()),(v,Crest.read(True,b),Crest.read(False,y))
        assert y==convert(True,b)and b==convert(False,y)
        assert y not in seen
        seen[y]=b
        for k in range(3):
            if v.n is None:
                assert gr.decode(v.raw(k))==bt_step(b,k)
                assert step(v.table(),k)==v.branch(k).table()
                assert v.branch(k).form()==v.raw(k+int(k>0)),(v,k)
            elif v.m:assert gr.decode(v.code(k))==bt_step(b,k)
    seq=sorted(seen)
    for a,b in zip(seq,seq[1:]):assert seen[a]<seen[b],(a,b,Crest.read(False,a),Crest.read(False,b))
    return len(seen)

if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))
