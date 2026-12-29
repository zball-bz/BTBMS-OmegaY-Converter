"""同根递归表的物理签发界、价格阶段和移位。"""
from collections import Counter
from dataclasses import dataclass
from random import Random
from full import raw_steps as raw
from low.native_bt import bt_step,_word,_prefix
try:
    from experimental.fan import Fan,Pack,samples,plus,prefix,rename,zero,trail,follow,w,gr
    from experimental.crest_fork_checks import physical
except ModuleNotFoundError:
    from fan import Fan,Pack,samples,plus,prefix,rename,zero,trail,follow,w,gr
    from crest_fork_checks import physical


@dataclass(frozen=True)
class Phase:
    price:tuple
    owner:int=-1 # 纯字无实账户
    initial:tuple=() # 只用于首个零

    def letter(self):
        return w.degree(self.price)-int(self.owner>=0),self.owner

    def ceiling(self,v):
        if self.owner<0:return self.price
        a=v.ends[self.owner]
        return plus(prefix(self.price)if a==w.root(self.price)else self.price,a,0)


def schedule(v):
    history=zero(v.d)
    seq=[]
    for s,z in enumerate(v.parts,1):
        reports=[]
        for f in trail(history,z.stem):
            i=w.root(f.prior);M=history[1][i]
            if w.root(M)==i and prefix(M)==prefix(f.prior):
                reports=[] if not i else list(seq[i-1][:-1])
                if not f.full:reports.append(Phase(rename(M,v.ends),i))
            else:
                assert M>=prefix(f.prior)and not f.full
                reports.append(Phase(rename(prefix(f.prior),v.ends),i))
        t=v.ends[s-1]
        R=rename(f.prior,v.ends)
        u=w.root(R)
        if z.tail:
            if t>u:
                reports.append(Phase(R,s-1))
                base=plus(R,t,z.j-1)
            else:
                if f.full:reports.append(Phase(R,s-1))
                base=plus(prefix(R),t,z.j-1)
            if z.j>1:reports.append(Phase(base))
            for shift,k in enumerate(z.tail,1):
                P=plus(R,t+shift,k)
                reports.append(Phase(P,-1,base if not k else ()))
                base=P
        elif f.full:
            reports.append(seq[i-1][-1])
        elif z.j:reports.append(Phase(R))
        seq.append(tuple(reports))
        assert tuple(r.letter()for r in reports)==v.fees[s-1],(v,s,reports)
        history=follow(history,z)
    return tuple(seq)


def audit(v,stats):
    phases=schedule(v)
    for s,report in enumerate(phases,1):
        last=v.data[2][v.ends[s]-1]
        edge=()
        for p in report:
            ceiling=p.ceiling(v)
            root=w.root(p.price)
            mu=v.data[2][root-1]if root else plus((),0,v.d)
            if p.owner>=0:
                if p.owner:
                    assert mu>=p.price
                    assert v.ends[p.owner]>=root
                    assert v.layout()[v.ends[p.owner]-1]>=p.price
                    assert p.owner<s
                assert not edge or edge<ceiling,(v,s,p,edge)
                stats['same'if v.ends[p.owner]==root else 'later']+=1
            else:
                assert mu>=p.price
                if p.initial:assert edge<=p.initial<ceiling,(v,s,p,edge)
                assert edge<ceiling
                stats['positive'if w.degree(p.price)else 'static']+=1
            assert ceiling<=last,(v,s,p,ceiling,last)
            edge=ceiling
        assert all(a.letter()>=b.letter()for a,b in zip(report,report[1:]))
        stats['profiles']+=1


def run(D=2,L=2,M=3,cycles=8,seed=8231):
    rng=Random(seed);out=Counter()
    for v in samples(D,L,M):
        out['points']+=1
        audit(v,out)
        if v.top and v.m==1:continue
        for n in range(3):
            b=v.code(n)
            for _ in range(cycles):
                if not b:break
                physical(v,n,b,out)
                out['tables']+=1
                u=bt_step(gr.decode(b),rng.choice((0,0,1,1,2,3)))
                size=len(tuple(_word(u)))
                if size>1100:break
                if size>140 or size>8 and rng.random()<.09:
                    u=_prefix(u,rng.randint(1,size-1))
                b=gr.encode(u,check=False)
    return dict(out)


def transport(v,out):
    n=8+v.d
    p=v.width+1
    a=raw.step(v.table(),n)[:n*p+1]
    guards=tuple(range(2*p,n*p+1,p))
    prices=v.layout(p)
    for s,report in enumerate(schedule(v),1):
        x=p+v.ends[s]
        cap=prices[x-p-1]
        for ph in report:
            if not ph.owner:continue
            J=w.moved(ph.price,0,p)
            h=w.degree(J)
            A=[]
            for i in range(h):
                price=w.extend(A[-1][1]if A else J,guards[i],h-i-1)
                assert raw.Lookup(a).available(guards[i],price)
                A.append((guards[i],price))
            if ph.initial:
                A.append((guards[0],w.moved(ph.initial,0,p)))
            if ph.owner>0:
                owner=p+v.ends[ph.owner]
                fee=prices[owner-p-1]
                assert J<=fee
                b,r1,f=raw.insert(a,guards,owner,fee)
                xx=f(x)
                assert all(q<f(owner)and b[f(owner)][q]>=h and b[xx][q]>=h for q,h in A)
                assert all(h<b[-1][xx] for q,h in A),(v,x,owner,ph)
                out['same'if owner==w.root(J)else 'later']+=1
            else:
                b,r1,xx=a,guards,x
                assert all(h<cap and a[-1][q]>=h for q,h in A)
                if s==1 and v.top and v.m>1:
                    b,r1,f=raw.insert(a,guards,x,cap)
                    xx=f(x+1)
                    assert b[xx][f(x)]>cap
                    assert all(b[xx][u]>=h for u,h in A)
                    out['bridge']+=1
            c,r2,shift=raw.insert(b,r1,xx,b[-1][xx])
            d0,r3,lift=raw.insert(c,r2,p,plus((),p,v.d+1),shift(xx))
            for z in (lift(p),)+r3:
                assert all(d0[z][u]>=h for u,h in A)
                assert d0[z][p]>=plus((),p,v.d)
                assert all(d0[z][u]>=b[xx][u] for u in range(p+1,xx) if b[xx][u]<plus((),p,v.d+1))
                out['retained']+=len(A)
            out['moves']+=1


def probes(D=1,L=2,M=3):
    out=Counter()
    for v in samples(D,L,M,True):transport(v,out)
    return dict(out)


if __name__=='__main__':
    import sys
    print(run(*map(int,sys.argv[1:])))
    print(probes())


def chain(d):
    # 价格录有 d+2 对的最后一处，自付次数恰从 d 降到 0。
    return Fan(d,tuple(Pack(tuple((i,d+1-i)for i in range(s)),(d+1-s,))for s in range(1,d+2)))


def deep(limit=7):
    from full.embedding import bt_standard
    try:
        from experimental.fan_cover import start
    except ModuleNotFoundError:
        from fan_cover import start
    r=Random(8493);out=Counter()
    for d in range(1,limit+1):
        v=chain(d)
        assert w.standard(v.y())and bt_standard(v.bt())
        assert Fan.read(True,v.bt())==Fan.read(False,v.y())==v
        audit(v,out)
        for n in range(3):
            t=start(v,n,cert=True).check(out)
            for _ in range(14):
                if not t.a:break
                physical(v,n,t.f,out)
                t=t.move(r.randrange(3)if len(t.a)<25 else 0,out,False)
                if t.a:t.check(out)
    return dict(out)
