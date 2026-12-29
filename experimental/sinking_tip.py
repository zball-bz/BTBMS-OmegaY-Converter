"""同一首号的逐次降行，末次零及紧接一裸。"""
from dataclasses import dataclass
from collections import Counter
from random import Random
from itertools import combinations, pairwise
from experimental.positive_triangle import Triangle, gr, w, raw
from experimental.constant_path_cover import dict_rows, follows
from experimental.fan import K, opt, L, plus
from experimental.fan_drop import bill
from experimental.fan_cover import write, read
from full.embedding import bt_standard
from low.native_bt import _word,_prefix,bt_step


@dataclass(frozen=True)
class Fall:
    levels:tuple
    def __post_init__(self):
        d=self.levels
        if len(d)<2 or d[-1]!=0 or any(type(x)!=int for x in d) or any(u<=v for u,v in pairwise(d)):
            raise ValueError('要求严格下降的非负次数并以零结尾')
    @property
    def b(self):return len(self.levels)-1
    def table(self):
        return ((),)+tuple((plus((),0,d),)*(j+1) for j,d in enumerate(self.levels)) + ((plus((),0,0),)*(self.b+2),)
    def code(self,i,p=0,x=None):
        if x is None:x=i
        h=self.levels[i]
        W=K(self.levels[0]-1,p)
        if not h:return W
        return W+(K(h-1,x) if i else ())+opt(h-1)+L(0)
    def form(self):
        return ((),)+tuple(bill(self.code(i),i,i+1) for i in range(self.b+1))+(((self.b+1,gr.BARE),),)
    def terms(self):
        y=w.decode(self.table()); b=gr.decode(self.form())
        if not w.standard(y) or not bt_standard(b):
            raise ValueError("地址或换算表未通过原生标准性")
        return y,b
    def at(self,bt=False):return self.terms()[int(bt)]
    @classmethod
    def parse(cls,t,bt=False):
        t=tuple(t)
        if bt:
            f=gr.encode(t,check=False)
            d=(f[1][0][1][0]+1,)+tuple(c[1][1][0]+1 for c in f[2:-2])+(0,)
        else:d=tuple(w.degree(c[-1])for c in w.encode(t)[1:-1])
        z=cls(d)
        if t!=z.at(bt):raise ValueError('不在同首降行')
        return z


def translate(t,bt=False):return Fall.parse(t,bt).at(not bt)


@dataclass
class Cover:
    v:Fall
    a:tuple
    f:tuple
    pos:tuple
    mark:tuple
    def chart(self):
        self.special={}
        self.bounds=[]
        for j,c in enumerate(self.a):
            p,m=self.mark[j]
            D=self.v.levels
            P=plus((),p,D[m]) if m<len(D) else ()
            self.bounds.append(P)
            if not c:continue
            q=w.bad_root(c)
            if q>=0 and self.bounds[q]==c[q]:
                root,lab=self.mark[q]
                self.special[j]=(root,q,lab)
                assert (p,m)==(root,lab+1)
            for r,h in enumerate(c):
                if not h:continue
                assert h<=self.bounds[r],(j,r,h,self.bounds[r],self.mark)
                if h==self.bounds[r]:
                    assert q==r,(j,r,q,self.mark,c)
                    next_h=plus((),p,D[m]) if m<len(D) else ()
                    assert max(c[r+1:],default=())<=next_h,(j,r,c,next_h)
    def price(self,h,x):
        if not h:return ()
        if x in self.special and w.peak(self.a[x])==h:
            p,s,l=self.special[x]
            B=self.v.code(l,p,s)
        else:
            d=self.v.levels[0]
            B=()
            for j,(_,p,k) in enumerate(h[:-1]):
                assert k<d,(self.v,h,self.mark)
                B+=K(d-1,p)
                d=k
            B+=opt(d)
        return read(B,self.pos)
    def check(self,st):
        self.chart()
        nodes=dict_rows(self.f)
        assert len(self.pos)==len(self.a)
        assert all(x<y for x,y in pairwise(self.pos))
        for x,c in enumerate(self.a):
            costs={}
            for j,h in enumerate(c):
                if not h:continue
                W=self.price(h,x);costs[h]=W
                assert follows(nodes,self.pos[x],self.pos[j],W),(self.v,x,j,h,W,self.pos,self.mark)
                st['bills']+=1
            vals=[costs[h]for h in sorted(costs)]
            assert all(a<b for a,b in pairwise(vals))
        st['table']+=1
    def move(self,n,st,cert=False):
        a=raw.step(self.a,n)
        x=len(self.a)-1
        q=w.bad_root(self.a[-1])
        if not n or q<0:
            pos=self.pos[:-1];return Cover(self.v,a,self.f[:pos[-1]+1]if pos else (),pos,self.mark[:-1])
        m=list(self.mark[:-1])
        for k in range(1,n+1):
            for p,h in self.mark[q:x]:
                m.append((p if p<q else p+k*(x-q),h))
        self.chart();g=Cover(self.v,a,(),self.pos,tuple(m))
        g.chart()
        W=max(g.price(h,x)for h in a[x][q:])
        assert W<self.price(self.a[x][q],x),(self.v,q,a[x],W,self.price(self.a[x][q],x))
        z=self.pos[q]
        f=write(self.f,z,W,n,cert)
        pos=self.pos[:-1]+tuple(t+k*(self.pos[-1]-z) for k in range(1,n+1)for t in self.pos[q:-1])
        if x in self.special:st['active']+=1
        return Cover(self.v,a,f[:pos[-1]+1],pos,tuple(m))


def start(v,n):
    f=gr.step(v.form(),n)
    a=raw.step(v.table(),n)
    assert len(a)==len(f)
    return Cover(v,a,f,tuple(range(len(f))),tuple((0,min(v.b+1,i))for i in range(len(a))))


def check(v,st,rng,rounds=12):
    y,b=v.terms()
    assert translate(y)==b and translate(b,True)==y
    assert Triangle.from_y(y).form()==v.form()
    st['duals']+=1
    for n in (0,1,2):
        C=start(v,n)
        for j in range(rounds+1):
            if not C.a:break
            C.check(st)
            t=0 if len(C.f)>150 or len(C.a)>25 else rng.choice((0,0,1,1,2,2,3))
            C=C.move(t,st,cert=j<1)


def series(D):
    for i in range(1,D+1):
        for k in range(1,i+1):
            for tail in combinations(range(1,i),k-1):
                yield Fall((i,)+tail[::-1]+(0,))

def run(d=5,rounds=12,seed=455):
    st=Counter();rng=Random(seed)
    for v in series(d):
        try:check(v,st,rng,rounds)
        except Exception:print(v,flush=True);raise
    return dict(st)


if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))
