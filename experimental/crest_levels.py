"""第一组末个高点的双对费用可继续降低末次，之后再接其它低组。"""
from __future__ import annotations
from dataclasses import dataclass
from itertools import combinations_with_replacement
try:
    from experimental.crest_fork import Crest, Part,Mix,one,two,gr,w,bare,pay,mix
except ModuleNotFoundError:
    from crest_fork import Crest, Part,Mix,one,two,gr,w,bare,pay,mix

@dataclass(frozen=True)
class Levels:
    d:int
    top:tuple[int,...]
    degrees:tuple[int,...]
    low:tuple[Part,...]=()

    def __post_init__(self):
        Crest(self.d,self.top,len(self.degrees),self.low)
        if not self.degrees or min(self.degrees)>=self.top[-1]:
            raise ValueError("需要降低过末次")
        if any(type(i)is not int or i<0 or i>j for i,j in zip(self.degrees,self.top[-1:]+self.degrees)):
            raise ValueError("需要非增非负整数串")

    @property
    def n(self):return len(self.degrees)

    @property
    def parts(self):return (Part(self.d,self.top),)+(Part(self.d),)*self.n+self.low

    m,width,r=Crest.m,Crest.width,Crest.r

    def layout(self,p):
        out=list(Crest.layout(self,p))
        b=len(self.top)
        for j,t in enumerate(self.degrees):
            out[b+j]=two(p,self.d,p+b,t)
        return tuple(out)

    def fee(self,p,s):
        if s==1 or s>self.n+1 or self.degrees[s-2]==self.top[-1]:return Crest.fee(self,p,s)
        g=p+s;x=g+1
        h=self.degrees[s-2]
        u=self.v(p,g)[:-1]+((g,(self.top[-1]-1,(((x,bare),(p+1,bare)),))),)
        if h:u+=((g,(h,())),)
        return u

    table,y,v,rows,form,bt,at,code=(Crest.table,Crest.y,Crest.v,Crest.rows,Crest.form,Crest.bt,Crest.at,Crest.code)

    @classmethod
    def read_table(cls,a):
        if len(a)<4 or any(not x for x in a[-1]):return None
        d=w.degree(a[1][0])-1
        c=a[-1];i=1
        while i<len(c)and len(c[i])==3 and c[i][0]==(0,0,d+1)and c[i][1][1]==i:i+=1
        b=i-1
        while i<len(c)and len(c[i])==3 and c[i][0]==(0,0,d+1)and c[i][1][1]==b:i+=1
        degrees=tuple(map(w.degree,c[b+1:i]))
        # 先将所有重复次数恢复为未降低的原价，使其余部分可以共用最高组的反读。
        full=tuple(u[:b+1]+(u[b],)*(min(i,len(u))-b-1)+u[i:] if len(u)>b+1 else u for u in a)
        v=Crest.read_table(full)
        if v is None:return None
        try:z=cls(d,v.top,degrees,v.low)
        except ValueError:return None
        return z if z.table()==a else None

    @classmethod
    def read_form(cls,f):
        if len(f)<4 or f[0] or not f[1]:return None
        d=f[1][0][1][0]
        top=tuple(u for _,(u,_)in f[1][1+int(d>0):-1])
        if not top:return None
        v=Crest(d,top)
        n=[];low=[]
        for s,c in enumerate(f[3:],2):
            U=tuple((i,t)for i,t in c if i==s)
            V=v.v(0,s)
            if U==V:n.append(top[-1])
            elif U[:len(V)-1]==V[:-1] and len(U)>=len(V)and U[len(V)-1][1][1]:
                n.append(U[len(V)][1][0] if len(U)>len(V)else 0)
            else:
                if len(U)<2:low.append(Part(0));continue
                h,u=U[1][1]
                low.append(Part(h,tuple(i for _,(i,_)in U[1+int(bool(u))+int(h>0):])))
        try:z=cls(d,top,tuple(n),tuple(low))
        except ValueError:return None
        return z if z.form()==f else None

    read=classmethod(Crest.read.__func__)

    def label(self):
        def line(a):return ','.join(map(str,a))
        return '/'.join((str(self.d),line(self.top),line(self.degrees),*(line((z.h,)+z.tail)for z in self.low)))

    @classmethod
    def parse(cls,s):
        d,t,n,*rest=s.strip().replace('，',',').split('/')
        def row(t):return tuple(map(int,t.split(',')))
        return cls(int(d),row(t),row(n),tuple(Part(row(x)[0],row(x)[1:])for x in rest))

def convert(bt,t):
    q=Levels.read(bt,t)
    if q is None:raise ValueError("不在降低末次的表内")
    return q.at(not bt)


def points(D=2,L=2,M=1,N=3):
    for d in range(1,D+1):
        tails=[()]+[v.parts for v in mix(d,L,M) if v.d==v.r==d]
        for b in range(1,L+1):
            for top in combinations_with_replacement(range(d,0,-1),b):
                for n in range(1,N+1):
                    for degrees in combinations_with_replacement(range(top[-1],-1,-1),n):
                        if min(degrees)==top[-1]:continue
                        for z in tails:yield Levels(d,top,degrees,z)


def run(D=2,L=2,M=1,N=3):
    from low.native_bt import bt_step
    from full.embedding import bt_standard
    seen={}
    for v in points(D,L,M,N):
        y,b=v.y(),v.bt()
        assert w.standard(y)and bt_standard(b),(v,y,b)
        assert v==Levels.read(True,b)==Levels.read(False,y)==Levels.parse(v.label()),(v,Levels.read(True,b),Levels.read(False,y))
        assert y==convert(True,b)and b==convert(False,y)
        assert y not in seen
        seen[y]=b
        for k in range(3):assert gr.decode(v.code(k))==bt_step(b,k)
    seq=sorted(seen)
    for a,b in zip(seq,seq[1:]):assert seen[a]<seen[b],(a,b,Levels.read(False,a),Levels.read(False,b))
    return len(seen)

if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))
