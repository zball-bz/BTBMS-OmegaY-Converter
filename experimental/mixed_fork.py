"""同一根下的非增组。空元组代表单对，非空元组代表一组严格渐增的双对地址。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from itertools import combinations_with_replacement
from experimental.three import G, pay, B as bare
from full import grades as gr,weak_y as w


def one(p,h):
    return w.extend((),p,h)


def two(p,h,u,k):
    return w.extend(one(p,h+1),u,k)


@dataclass(frozen=True,order=True)
class Part:
    h:int
    tail:tuple[int,...]=()

    @property
    def width(self):
        return len(self.tail) or 1

    @property
    def level(self):
        return 2*self.h+bool(self.tail)

    def check(self,d):
        if type(self.h)is not int or not 0<=self.h<=d:
            raise ValueError("需要 0≤h≤d")
        if self.tail:
            if self.h==d or any(type(x)is not int or not 0<=x<=self.h for x in self.tail):
                raise ValueError("非空尾串要求 h<d 且各次均在 0 与 h 之间")
            if any(a<b for a,b in zip(self.tail,self.tail[1:])):
                raise ValueError("次序必须非增")


@dataclass(frozen=True)
class Mix:
    d:int
    parts:tuple[Part,...]
    r:int

    def __post_init__(self):
        if not self.parts or type(self.d)is not int or type(self.r)is not int:
            raise ValueError("需要非空组表和整数次数")
        for q in self.parts:q.check(self.d)
        if not self.parts[0].h<=self.r<=self.d:
            raise ValueError("需要 h₁≤r≤d")
        if any(p.level<q.level or p.level==q.level and p.tail for p,q in zip(self.parts,self.parts[1:])):
            raise ValueError("各组应按双对在同档的单对以前排列；同档双对合写一组")

    @property
    def m(self):return len(self.parts)

    @property
    def width(self):return sum(u.width for u in self.parts)

    def layout(self,p):
        x=p+1
        out=[]
        for u in self.parts:
            if u.tail:
                for k in u.tail:
                    out.append(two(p,u.h,x,k))
                    x+=1
            else:
                out.append(one(p,u.h))
                x+=1
        return tuple(out)

    def table(self):
        b=(one(0,self.d+1),)+self.layout(0)
        return tuple(b[:i] for i in range(len(b)))+((one(0,self.r+1),)+b[1:],)

    @lru_cache(maxsize=2048)
    def y(self):
        return w.decode(self.table())

    def fee(self,p,s):
        """s 为一基组号。"""
        g=p+s
        x=g+1
        q=self.parts[s-1]
        h=q.h
        if not q.tail or s==1:
            c=pay(g,self.d,h,x,p)
        else:
            v=(h,(((x,bare),(g-1,bare)),))
            c=pay(g,self.d,0,x,p)+((g,v),)
            if h:c+=((g,(h,())),)
        return c+tuple((g,(k,()))for k in q.tail)

    @lru_cache(maxsize=4096)
    def rows(self,p=0):
        cols=[G(self.d,p)]
        for s in range(1,self.m+1):
            g=p+s
            c=self.fee(p,s)
            tail=gr.rest(cols[-1],g,c,g+1)
            tail=gr._move((tail,),lambda t:t+1 if t>=g else t)[0]
            if s==self.m:
                tail=tuple((a,h)for a,h in tail if a!=p)
                if self.r>self.parts[0].h:tail+=((p,(self.r,())),)
                tail+=((p,bare),)
            cols.append(c+tail)
        return tuple(cols)

    def form(self):return ((),)+self.rows()
    def bt(self):return gr.decode(self.form())
    def at(self,bt):return self.bt() if bt else self.y()

    def code(self,n):
        if type(n)is not int or n<0:raise ValueError("支号无效")
        out=[()]
        for i in range(n+1):
            a=self.rows(i*(self.m+1))
            out+=a[:-1]
            if i<n:out.append(a[-1][:-1])
        return tuple(out)

    @classmethod
    def read_form(cls,f):
        if len(f)<3 or f[0] or not f[1] or any(len(c)<2 for c in f[2:]):
            return None
        d=f[1][0][1][0]
        parts=[]
        for g,c in enumerate(f[2:],1):
            words=[v for a,v in c[1:] if a==g]
            if not words:
                parts.append(Part(0))
                continue
            h,u=words[0]
            start=int(bool(u))+int(h>0)
            tail=tuple(v for v,_ in words[start:])
            parts.append(Part(h,tail))
        p,(u,_)=f[-1][-2]
        r=u if p==0 else parts[0].h
        try:v=cls(d,tuple(parts),r)
        except ValueError:return None
        return v if v.form()==f else None

    @classmethod
    def read_table(cls,a):
        if len(a)<3 or len(a[1])!=1:return None
        d=w.degree(a[1][0])-1
        c=a[-1]
        parts=[]
        j=1
        while j<len(c):
            e=c[j]
            if len(e)==2:
                parts.append(Part(w.degree(e)))
                j+=1
            elif len(e)==3:
                k=j+1
                while k<len(c) and len(c[k])==3 and c[k][0]==e[0]:k+=1
                parts.append(Part(e[0][2]-1,tuple(w.degree(q)for q in c[j:k])))
                j=k
            else:
                return None
        try:v=cls(d,tuple(parts),w.degree(c[0])-1)
        except ValueError:return None
        return v if v.table()==a else None

    @classmethod
    def read(cls,bt,t):
        return cls.read_form(gr.encode(t,check=False)) if bt else cls.read_table(w.encode(t,check=False))

    def label(self):
        return "/".join((str(self.d),str(self.r),*(",".join(map(str,(u.h,*u.tail)))for u in self.parts)))

    @classmethod
    def parse(cls,text):
        d,r,*groups=text.strip().replace("，",",").split("/")
        parts=[]
        for g in groups:
            a,*b=map(int,g.split(","))
            parts.append(Part(a,tuple(b)))
        return cls(int(d),tuple(parts),int(r))


def convert(bt,t):
    v=Mix.read(bt,t)
    if v is None:raise ValueError("不在这类高位置表内")
    return v.at(not bt)


def points(D=2,L=2,M=3,novel=False):
    for d in range(D+1):
        pool=tuple(Part(h,tail) for h in range(d+1) for b in range(1+(L if h<d else 0))
                   for tail in combinations_with_replacement(range(h,-1,-1),b))
        for m in range(1,M+1):
            for a in combinations_with_replacement(pool,m):
                if any(u.level==v.level and u.tail for u,v in zip(a,a[1:])):
                    continue
                if novel and not any(u.tail for u in a[:-1]):continue
                parts=a[::-1]
                for r in range(parts[0].h,d+1):
                    yield Mix(d,parts,r)


def run(D=3,L=2,M=3):
    from low.native_bt import bt_step
    from full.embedding import bt_standard
    all_pairs={}
    for q in points(D,L,M):
        y,b=q.y(),q.bt()
        assert w.standard(y),q
        assert bt_standard(b),q
        assert q==Mix.read(True,b)==Mix.read(False,y)==Mix.parse(q.label())
        assert y==convert(True,b)and b==convert(False,y)
        assert y not in all_pairs
        all_pairs[y]=b
        for n in range(3):
            assert gr.decode(q.code(n))==bt_step(b,n)
    values=[all_pairs[y]for y in sorted(all_pairs)]
    assert all(a<b for a,b in zip(values,values[1:]))
    q=Mix(10**20,(Part(10**18,(10**11,5)),Part(10**12),Part(10**9,(4,2)),Part(2)),10**19)
    assert q==Mix.read_table(w.encode(q.y(),check=False))==Mix.read_form(q.form())
    return len(all_pairs)


if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))
