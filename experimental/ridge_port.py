"""允许第一次从 0 自身付款。核对移动根和单源图的端口，见 ridge_graph.md。"""
from dataclasses import dataclass
from random import Random
from full import weak_y as wy
from .chain_fair import _available, _shift, _match, _all_profiles
from .ridge import pair



def _one(y,count=1):
    t,p=wy._unpack(y,True)
    seam,a=wy._seam(t,p)
    start=len(y)-1
    width=start-a
    assert a>=0 and count>=1
    end=start+count*width
    out=list(t[:-1])
    vals=list(y[:-1])
    for x in range(start,end):
        k=a+1+(x-a-1)%width
        c=seam if x==start else wy._copy(p,out,out[k],a,x-k)
        v=wy._save(p,c)
        out.append(c)
        vals.append(v)
        if x+1<end:p.append(wy._profile(p,c,v))
    return tuple(vals)


def _clip(t,p,c,u,h,x):
    assert 0<=c<u<=x and h and h<=t[u][c] and _available(p[c],h)
    return tuple(min(a,p[j].floor(h,strict=j>c)) for j,a in enumerate(t[u]))+((),)*(x-u)


def _fire(t,c,u,h):
    _,p=_all_profiles(t)
    h0=_clip(t,p,c,u,h,u)
    assert wy.bad_root(h0)==c
    out=list(t[:u])+[t[c]+(p[c].floor(h,strict=True),)+h0[c+1:]]
    for j in range(c+1,len(t)):
        out.append(wy._copy(p,out,t[j],c,u-c))
    t=tuple(out)
    _all_profiles(t)
    return t


def _lower(t,c,u,h):
    tab,p=wy._unpack(t,True)
    new=_clip(tab,p,c,u,h,len(tab)-1)
    v=wy._save(p,new,check=True)
    assert v<=t[-1]
    y=t[:-1]+(v,)
    assert wy._seam(*wy._unpack(y,True))[1]==c
    return y


@dataclass(frozen=True)
class Port:
    d:int
    es:tuple
    y:tuple
    f:tuple
    marker:int

    @property
    def floor(self):
        return wy.extend(wy.extend((),0,self.d+1),1,self.d)

    def check(self):
        t=wy._unpack(self.y,True)[0]
        n=len(self.es)-1
        assert 2<=self.marker<n
        assert self.es[n][self.marker]>=self.floor
        assert self.y[-1]==self.y[-2]+2
        assert self.f[-1]==len(t)-2
        assert all(t[-1][i] for i in self.f)
        for j in range(2,n):
            i=self.f[j]
            assert i+1<self.f[j+1]
            assert t[i+1][i]>=_shift(self.floor,self.f) and t[-1][i+1]
        assert all(self.es[j][i]>=self.floor for i in range(2,n) for j in range(i+1,n))
        _match(self.es,self.y,self.f)

    @staticmethod
    def begin(d,m):
        y0,_=pair(d)
        es=wy.encode(wy.step(y0,m))
        y=wy.step(y0,2*m+2)
        f=tuple(2*i for i in range(m+2))
        y=y[:-1]+(y[-2]+2,)
        z=Port(d,es,y,f,m)
        assert y<y0
        z.check()
        return z

    def run(self,script,target):
        x=len(self.y)-1
        width=x-wy._seam(*wy._unpack(self.y,True))[1]
        y=_one(self.y,len(script)+1)[:x+len(script)*width+1]
        rail=[x+i*width for i in range(len(script)+1)]
        f=self.f
        es=self.es
        marker=self.marker
        for c,u,h in script:
            _match(es,y,f)
            x=rail[-1]
            y0=_lower(y,f[c],f[u],_shift(h,f))
            w=x-f[c]
            es=_fire(es,c,u,h)
            f=f[:u]+tuple(i+w for i in f[c:])
            marker+=u-c if marker>=c else 0
            rail=[i+w for i in rail[:-1]]
            y=_one(y0)[:rail[-1]+1]
            _match(es,y,f)
        assert 2<=target<marker
        n=len(es)-1
        x=len(y)-1
        h=self.floor
        y0=_lower(y,f[marker],f[n],_shift(h,f))
        es=_fire(es,marker,n,h)[:n+1]
        f=f[:n]+(x,)
        y=_one(y0)[:x+2]
        assert y[-1]>=y[-2]+2
        y=y[:-1]+(y[-2]+2,)
        result=Port(self.d,es,y,f,target)
        assert y<self.y
        result.check()
        return result


def test(depth=2,iters=1,seed=124343):
    R=Random(seed)
    cnt=0
    peak=0
    for d in range(depth):
        for j in range(iters):
            u=3+j%2
            port=Port.begin(d,u+2)
            H=wy.extend((),0,d+1)
            script=[(0,u,H)]
            es=_fire(port.es,*script[0])
            for v in range(1+(j%2)):
                _,p=_all_profiles(es)
                opts=[(a,b,h)for a in range(u,len(es)-2)
                      for b in range(a+1,len(es)-1)
                      for h in tuple(p[a].available)+(wy.extend((),a,d+1),)
                      if port.floor<h<=es[b][a]]
                act=R.choice(opts)
                if j==0:
                    act=(u,u+1,wy.extend((),u,d+1))
                script.append(act)
                es=_fire(es,*act)
            q=port.run(script,R.randrange(u,len(es)-2))
            peak=max(peak,len(q.y))
            cnt+=1
    print("单根准备、后续准备及换标记",cnt,"组，最大词长",peak)


if __name__=="__main__":
    import sys
    test(*map(int,sys.argv[1:]))
