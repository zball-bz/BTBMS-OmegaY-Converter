"""降次第二地址的真实跨缝价格。"""
from collections import Counter
from random import Random
try:
    from experimental.crest_fork_cover import State,start as init,cn,o,word
    from experimental.crest_levels import Levels,points
except ModuleNotFoundError:
    from crest_fork_cover import State,start as init,cn,o,word
    from crest_levels import Levels,points

class Active(State):
    def price(self,h):
        if len(h)>2 and h[0][2]==self.v.d+1:
            p=h[0][1];q=h[1][1];j=h[1][2]
            g=self.gam[p,q];z=self.v.top
            b=cn.first_gap(g,z);k=z[b]
            assert j<=k
            if j<k:
                r=(o.named(self.pos[p],self.v.d),)+word((self.v.d,)+z[:b])
                r+=(o.named(self.pos[q],k-1),)
                return r+(self.poly(h[1:],(j,)) if j else ())
        return super().price(h)

    @classmethod
    def upgrade(cls,x):
        return cls(x.v,x.a,x.f,x.pos,x.marks)

    def move(self,n,stats,cert=False):return Active.upgrade(super().move(n,stats,cert))


def start(v,n,cert=False):return Active.upgrade(init(v,n,cert))


def run(D=2,L=2,M=1,N=3,cycles=16,seed=6502):
    rng=Random(seed);out=Counter()
    for v in points(D,L,M,N):
        out['points']+=1
        for n in range(3):
            q=start(v,n,n==0).check(out)
            out['starts']+=1
            for i in range(cycles):
                if not q.a:break
                k=0 if len(q.f)>160 or len(q.a)>22 else rng.choice((0,0,1,1,2))
                q=q.move(k,out,n==0 and i<3)
                if q.a:q.check(out)
                out['steps']+=1
    return dict(out)

if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))
