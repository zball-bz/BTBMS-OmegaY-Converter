"""弱 ω-Y 对角点以内的任意元数反射图。辅助表与原生位置分开。
见 chain_fair.md。位置均从零计。脚本只复查物理端口和有限次预备。
"""
from __future__ import annotations
from dataclasses import dataclass
from itertools import combinations_with_replacement
from random import Random
from full import weak_y as wy
from .cnf_upper import y_diagonal


def _shift(t, f):
    if not t:
        return ()
    return tuple((0, f[p], d) for p,d in wy.pairs(t))+(wy.END,)


def _all_profiles(t):
    y = wy.decode(t, check=True)
    a, p = wy._unpack(y, False)
    assert a==t
    if a:
        p.append(wy._profile(p, a[-1], y[-1]))
    return y,p


def _available(p, h):
    return not h or p.floor(h)==h


def _clip(t, p, c, u, h, x):
    """实际末列 X≥U，强制坏根 C，保留严格低于 h 的跨缝边。"""
    assert 0<c<u<=x and h and h<=t[u][c] and _available(p[c],h)
    return tuple(min(a,p[j].floor(h,strict=j>c)) for j,a in enumerate(t[u]))+((),)*(x-u)


def _fire(t, c, u, h):
    """在辅助表中插入副本。旧位置 σi=i+(u-c) 当 i≥c。"""
    _,p=_all_profiles(t)
    h0=_clip(t,p,c,u,h,u)
    assert wy.bad_root(h0)==c
    seam=t[c]+(p[c].floor(h,strict=True),)+h0[c+1:]
    out=list(t[:u]) + [seam]
    for j in range(c+1,len(t)):
        out.append(wy._copy(p,out,t[j],c,u-c))
    result=tuple(out)
    _all_profiles(result)
    return result


def _lower(t,c,u,h):
    """在真正的原生词上降末，检查端点及首次接缝。"""
    tab,p=wy._unpack(t,True)
    new=_clip(tab,p,c,u,h,len(tab)-1)
    v=wy._save(p,new,check=True)
    assert v<=t[-1]
    y=t[:-1]+(v,)
    a,b,q=wy.cut(y)
    assert q==c and a[-1]==new and b[c]==p[c].floor(h,strict=True)
    return y


def _match(es, y, f):
    """核对每个用选列号写成的可用地址，以及在其上的全部语义边。"""
    tab,p=wy._unpack(y,True)
    assert len(f)==len(es) and f[-1]<len(y)-1
    _,q=_all_profiles(es)
    for x,i in enumerate(f):
        for h in q[x].available:
            assert _available(p[i], _shift(h,f))
        for z in range(x+1,len(f)):
            j=f[z]
            v=tab[j][i]
            u=es[z][x]
            assert (not v)==(not u)
            if u:
                assert _shift(u,f)<=v
                if wy.root(u)==x and len(u)==2:
                    a=wy.extend((),x,wy.degree(u)+1)
                else:
                    a=next((a for a in q[x].available if a>u),wy.extend((),x,0))
                assert _shift(a,f)>v


@dataclass(frozen=True)
class Port:
    exps:tuple[int,...]    # P 的 d_i 均为正，后面恰有 n 个 0
    es:tuple              # 含辅助末哨
    y:tuple               # 真实标准 Y 词
    f:tuple[int,...]       # 头、底哨和语义点、末哨的实际位置
    marker:int

    @property
    def left(self):
        return len(self.exps)

    @property
    def floor(self):
        return wy.extend(wy.extend((),0,self.exps[0]),self.left-1,0)

    @property
    def top(self):
        k=len(self.exps)-2
        return wy.extend((),k,self.exps[k])

    def check(self):
        t=wy.encode(self.y)
        l=self.left
        n=len(self.es)-1
        assert l<=self.marker<n
        assert self.es[n][self.marker]>=self.floor
        assert self.f[:l]==tuple(range(l))
        assert self.y[-1]==self.y[-2]+2
        assert self.f[-1]==len(t)-2
        assert all(t[-1][i] for i in self.f)
        for j in range(l,n):
            i=self.f[j]
            assert i+1<self.f[j+1]
            assert t[i+1][i]>=self.floor and t[-1][i+1]
        assert all(self.es[j][i]>=self.floor for i in range(l,n) for j in range(i+1,n))
        _match(self.es,self.y,self.f)

    @staticmethod
    def begin(exps,width):
        assert width>=2 and exps[-1]==0 and exps[0]>0
        root=y_diagonal(exps)
        l=len(exps)
        es=wy.encode(wy.step(root,width+1))
        f=tuple(range(l))+tuple(l+2*x for x in range(width+1))
        y=wy.step(root,2*width+2)
        assert f[-1]==len(y)-2
        y=y[:-1]+(y[-2]+2,)
        result=Port(exps,es,y,f,l+width-1)
        assert y<root
        result.check()
        return result

    def choices(self):
        l=self.left
        _,p=_all_profiles(self.es)
        for c in range(l,len(self.es)-2):
            for u in range(c+1,len(self.es)-1):
                for h in p[c].available:
                    if self.floor<h<=self.es[u][c]:
                        yield c,u,h

    def run(self,script,y_target,*,verify=True):
        """script 不含末次重置。y_target 指准备后的辅助表中的位置。"""
        count=len(script)
        x=len(self.y)-1
        _,_,root=wy.cut(self.y)
        span=x-root
        y=wy.step(self.y,count+1)[:x+count*span+1]
        rail=[x+i*span for i in range(count+1)]
        f=self.f
        es=self.es
        marker=self.marker
        assert y<self.y and wy.standard(y)
        for c,u,h in script:
            assert self.left<=c<u<len(es)-1 and self.floor<h<=es[u][c]
            if verify:_match(es,y,f)
            x=rail[-1]
            y0=_lower(y,f[c],f[u],_shift(h,f))
            w=x-f[c]
            es=_fire(es,c,u,h)
            f=f[:u]+tuple(i+w for i in f[c:])
            marker+=u-c if marker>=c else 0
            rail=[i+w for i in rail[:-1]]
            y=wy.step(y0,1)[:rail[-1]+1]
            if verify:
                assert wy.standard(y)
                assert all(wy.encode(y)[-1][i] for i in f)
                _match(es,y,f)
        assert self.left<=y_target<marker
        n=len(es)-1
        x=len(y)-1
        h=self.floor
        y0=_lower(y,f[marker],f[n],h)
        es=_fire(es,marker,n,h)[:n+1]
        f=f[:n]+(x,)
        y=wy.step(y0,1)[:x+2]
        assert y[-1]>=y[-2]+2
        y=y[:-1]+(y[-2]+2,)
        result=Port(self.exps,es,y,f,y_target)
        assert y<self.y
        if verify:result.check()
        return result


def test(seed=855711):
    rng=Random(seed)
    count=0
    paid=0
    records=[]
    for exps in [(1,0),(1,0,0),(1,0,0,0),(2,0),(1,1,0),(2,1,0),(2,2,0),(3,0),(3,2,0,0)]:
        p=Port.begin(exps,3)
        budget=18 if exps[0]<2 else 6 if exps[0]==2 else 2
        for rep in range(budget):
            q=p
            what=[]
            for phase in range(2 if rep%2==0 and exps[0]<3 else 1):
                marker=q.marker
                script=[]
                es=q.es
                maxsteps=(2 if exps[0]==1 else 1) if phase==0 else 1
                for j in range(rng.randrange(1,maxsteps+1)):
                    m=Port(exps,es,(),(),marker)
                    c,u,h=rng.choice(list(m.choices()))
                    script.append((c,u,h))
                    marker+=u-c if marker>=c else 0
                    es=_fire(es,c,u,h)
                if marker<=q.left:break
                target=rng.randrange(q.left,marker)
                what.append((script,target))
                try:q=q.run(script,target)
                except Exception:
                    print("失败",exps,what,flush=True)
                    raise
                records.append((len(q.y),len(q.es)))
                count+=1
                paid+=len(script)
    print("已核对",count,"次重置，",paid,"次准备，最大词长",max(records)[0])

if __name__=="__main__":
    test()
