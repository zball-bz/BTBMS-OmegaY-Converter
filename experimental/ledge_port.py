"""带不作末点的辅助列，重复在固定间隔内加入活动块。见 ledge.md。"""
from __future__ import annotations
from dataclasses import dataclass
from full import weak_y as wy
from .ledge import pair
from .chain_fair import _match, _shift
from .ridge_port import _fire, _lower, _one


def H(p,d):
    return wy.extend((),p,d+1)


def F(p,q,d):
    return wy.extend(H(p,d),q,d)


@dataclass(frozen=True)
class Port:
    d:int
    es:tuple
    y:tuple
    f:tuple
    marker:int
    main:tuple

    @property
    def floor(self):
        return F(4,5,self.d)

    def check(self):
        t=wy._unpack(self.y,True)[0]
        n=len(self.es)-1
        assert self.marker in self.main and self.marker<n
        assert self.es[n][self.marker]>=self.floor
        assert self.y[-1]==self.y[-2]+2
        assert self.f[-1]==len(t)-2
        assert all(t[-1][self.f[i]] for i in range(5,n+1))
        for j in self.main:
            if j>=n:continue
            i=self.f[j]
            assert i+1<len(t)-1
            assert t[i+1][i]>=_shift(self.floor,self.f)
            assert all(self.es[k][j]>=self.floor for k in range(j+1,n))
        assert all(self.es[k][j] for j in range(5,n) for k in range(j+1,n+1))
        _match(self.es,self.y,self.f)

    @staticmethod
    def begin(d,m):
        y0,_=pair(d)
        y=_one(y0,m)
        es=wy._unpack(y[:-1],True)[0]
        f=tuple(range(len(es)))
        y=y[:-1]+(y[-2]+2,)
        z=Port(d,es,y,f,len(es)-3,tuple(range(5,len(es)-1,2)))
        assert y<y0
        z.check()
        return z

    def run(self,script,target,*,verify=True):
        x=len(self.y)-1
        width=x-wy._seam(*wy._unpack(self.y,True))[1]
        y=_one(self.y,len(script)+1)[:x+len(script)*width+1]
        rail=[x+i*width for i in range(len(script)+1)]
        f=self.f
        es=self.es
        main=self.main
        marker=self.marker
        for c,u,h in script:
            if verify:_match(es,y,f)
            x=rail[-1]
            y0=_lower(y,f[c],f[u],_shift(h,f))
            w=x-f[c]
            es=_fire(es,c,u,h)
            f=f[:u]+tuple(i+w for i in f[c:])
            main=tuple(i for i in main if i<u)+((u,)if c==4 else ())+tuple(i+u-c for i in main if i>=c)
            marker+=u-c if marker>=c else 0
            rail=[i+w for i in rail[:-1]]
            y=_one(y0)[:rail[-1]+1]
            if verify:_match(es,y,f)
        assert target in main and target<marker
        n=len(es)-1
        x=len(y)-1
        h=self.floor
        y0=_lower(y,f[marker],f[n],_shift(h,f))
        es=_fire(es,marker,n,h)[:n+1]
        f=f[:n]+(x,)
        y=_one(y0)[:x+2]
        assert y[-1]>=y[-2]+2
        y=y[:-1]+(y[-2]+2,)
        result=Port(self.d,es,y,f,target,main)
        assert y<self.y
        if verify:result.check()
        return result


def test(depth=2, rounds=2):
    longest=0
    for d in range(depth):
        for j in range(1,rounds+1):
            p=Port.begin(d,6)
            c=9
            a=c+3
            # 从左向右依次在同一对的高根以前插入 j 个新主点。
            script=[(4,c,H(4,d))]+[(a+i,a+i+1,H(c,d))for i in range(j)]
            t=p.run(script,a+j)
            longest=max(longest,len(t.y))
            b=len(t.es)-1
            for i in range(a,a+j):
                assert t.es[i][c]==H(c,d)
                for m in range(i+1,a+j+1):
                    assert t.es[m][i]==F(c,i,d)
                assert t.es[b][i]>=F(c,i,d)
            assert t.es[a+j+1][a+j]==H(c,d)
    print("已核对",depth*rounds,"份含辅助列的端口，最大真实长度",longest)


if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))
