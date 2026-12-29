"""复算根分量降低各正号端点，以及非末号整价留在原位时的各条正支。"""
from collections import Counter
from random import Random
from full import raw_steps as raw
try:
    from experimental.fan_return import Return,inputs,w,gr,Pack
    from experimental.fan_cover import start
except ModuleNotFoundError:
    from fan_return import Return,inputs,w,gr,Pack
    from fan_cover import start


class Plus:
    def __init__(self,v):self.q=v
    def __getattr__(self,k):return getattr(self.q.v,k)
    def table(self):return self.q.table()
    def code(self,n):return gr.step(self.q.form(),n)


class Earlier(Plus):
    def __init__(self,q,n):
        super().__init__(q)
        v=q.v
        self.n=n
        self.m=v.m+n-1
        self.parts=v.parts[:-1]+(Pack(((0,q.h),)),)*n
        self.ends=v.ends[:-1]+tuple(v.ends[-1]+j for j in range(n))
        self.width=self.ends[-1]
        self.fees=v.fees[:-1]+(v.fees[0][:-1],)*n
    def table(self):return raw.step(self.q.table(),self.n)
    def code(self,n):return gr.step(gr.step(self.q.form(),self.n),n)


def run(D=2,L=2,M=3,cycles=20,seed=773):
    rng=Random(seed);out=Counter()
    for q in inputs(D,L,M):
        if q.case=='plus' and q.i<=q.v.d:
            points=[Plus(q)]
            out['plus']+=1
        elif q.case=='copy'and q.c>1 and q.v.parts[0].width>1:
            points=[Earlier(q,n)for n in range(1,4)]
            out['hidden']+=1
        else:continue
        for v in points:
            for j in range(3):
                t=start(v,j,cert=j==1).check(out)
                out['starts']+=1
                for i in range(cycles):
                    if not t.a:break
                    k=0 if len(t.f)>150 or len(t.a)>22 else rng.choice((0,0,1,1,2))
                    t=t.move(k,out,j==0 and i<3)
                    if t.a:t.check(out)
                    out['steps']+=1
    return dict(out)


if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))
