"""有限次数释放。额外位置始终直接贴在每个主点以后。见 dormant_ports.md。"""
from __future__ import annotations
from dataclasses import dataclass
from random import Random
from collections import Counter
from full import weak_y as wy
from .chain_fair import _all_profiles,_fire,_lower,_match,_shift
from .dormant import pair


def _group(d,t,x,count):
    """丢掉 x 及以后，从 x 开始放 count 个 F 相联主点及末哨。"""
    out=list(t[:x])
    h=t[x]
    for j in range(x,x+count+1):
        out.append(h)
        h=h+(wy.extend((),j,d),)
    return tuple(out)


def _tail(y,start,r,count):
    f=tuple(start+j*(r+1) for j in range(count+1))
    x=f[-1]
    assert y[x+1]>=y[x]+2
    return y[:x+1]+(y[x]+2,),f


@dataclass(frozen=True)
class Board:
    d:int
    e:tuple
    colors:tuple
    @property
    def nu(self):
        return wy.extend((),0,self.d)

    def insert(self,c,u,h):
        assert 1<=c<u<len(self.colors) and self.nu<h<=self.e[u][c]
        return Board(self.d,_fire(self.e,c,u,h),self.colors[:u]+self.colors[c:])

    def choices(self):
        _,p=_all_profiles(self.e)
        for c in range(1,len(self.colors)-1):
            for u in range(c+1,len(self.colors)):
                for h in p[c].available+(wy.extend((),c,self.d),):
                    if self.nu<h<=self.e[u][c]:yield c,u,h

    def release(self,x,count):
        r=self.colors[x]
        assert 1<=x and r>0 and count>=1
        return Board(self.d,_group(self.d,self.e,x,count),self.colors[:x]+(r-1,)*count)


@dataclass(frozen=True)
class Port:
    board:Board
    y:tuple
    f:tuple
    marker:int

    @classmethod
    def start(cls,d,s,count):
        assert d>=1 and s>=1 and count>=3
        y=wy.step(pair(d,s)[0],count+1)
        y,f=_tail(y,0,s-1,count)
        b=Board(d,_group(d,((),),0,count),(s-1,)*count)
        return cls(b,y,f,count-1).check()

    def check(self):
        b,y,f=self.board,self.y,self.f
        t=wy.encode(y)
        assert 1<=self.marker<len(f)-1 and f[0]==0
        assert len(f)==len(b.colors)+1 and f[-1]==len(y)-2 and y[-1]==y[-2]+2
        assert all(t[-1][j] for j in f)
        assert b.e[-1][self.marker]>=b.nu
        for i,r in enumerate(b.colors):
            j=f[i]
            assert t[j+1][j]>=b.nu and j+r<f[i+1]
            for k in range(1,r+1):
                assert t[j+k]==t[j]+(wy.extend((),j,b.d+1),)+((),)*(k-1)
                assert all(not col[j+k] for col in t[j+k+1:-1])
            for k in range(i+1,len(b.colors)):assert b.e[k][i]>=b.nu
        _match(b.e,y,f)
        return self

    def run(self,script,target,release=None):
        b,y,f,i=self.board,self.y,self.f,self.marker
        x=len(y)-1
        delta=x-wy.cut(y)[2]
        rail=[x+j*delta for j in range(len(script)+1)]
        y=wy.step(y,len(script)+1)[:rail[-1]+1]
        for c,u,h in script:
            _match(b.e,y,f)
            x=rail[-1]
            base=_lower(y,f[c],f[u],_shift(h,f))
            span=x-f[c]
            b=b.insert(c,u,h)
            f=f[:u]+tuple(j+span for j in f[c:])
            if i>=c:i+=u-c
            rail=[j+span for j in rail[:-1]]
            y=wy.step(base,1)[:rail[-1]+1]
            _match(b.e,y,f)
        if release is not None:
            x,count=release
            r=b.colors[x]
            base=y[:f[x]+r+1]
            assert wy.cut(base)[2]==f[x]
            y=wy.step(base,count+1)
            y,rest=_tail(y,f[x],r-1,count)
            b=b.release(x,count)
            f=f[:x]+rest
        else:
            assert 1<=target<i
            n=len(b.colors)
            x=len(y)-1
            base=_lower(y,f[i],f[n],b.nu)
            e=_fire(b.e,i,n,b.nu)[:n+1]
            b=Board(b.d,e,b.colors)
            f=f[:n]+(x,)
            y=wy.step(base,1)[:x+2]
            assert y[-1]>=y[-2]+2
            y=y[:-1]+(y[-2]+2,)
        assert y<self.y
        return Port(b,y,f,target).check()


def test(degrees=2,amount=24,seed=847):
    stats=Counter()
    rng=Random(seed)
    for d in range(1,degrees+1):
        for s in range(1,5):
            for rep in range(amount):
                p=Port.start(d,s,5)
                for j in range(4):
                    b=p.board
                    i=p.marker
                    script=[]
                    for _ in range(rng.randrange(3 if j==0 else 2)):
                        opts=list(b.choices())
                        if not opts:break
                        c,u,h=op=rng.choice(opts)
                        script.append(op)
                        b=b.insert(*op)
                        if i>=c:i+=u-c
                    possible=[x for x in range(1,len(b.colors))if b.colors[x]>0]
                    if possible and (i==1 or rng.random()<.72):
                        x=rng.choice(possible)
                        n=rng.randrange(1,5)
                        target=rng.randrange(1,x+n)
                        z=x,n
                        stats["after" if x>i else "before" if x<i else "at"]+=1
                    elif i>1:
                        z=None
                        target=rng.randrange(1,i)
                        stats["shift"]+=1
                    else:break
                    stats["preparations"]+=len(script)
                    p=p.run(script,target,z)
                    stats["max"]=max(stats["max"],len(p.y))
                    if len(p.y)>74:break
    return stats
if __name__=='__main__':
    import sys
    print(test(*map(int,sys.argv[1:])))

