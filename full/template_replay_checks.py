"""正档闭价插入的正反读与两侧独立许可。"""
from collections import Counter
from functools import cmp_to_key
from random import Random
if __package__:
    from .template_replay import *
else:
    from template_replay import *


def random_price(r,n,b,level,ordinary=False):
    if not level or r.random()<.46:
        opts=[(),(),old(r.randrange(4))]
        if not ordinary:
            vs=[r.choice([(),old(r.randrange(3)),((),)*r.randint(1,b),(((),),)]) for _ in range(r.randint(1,3))]
            row=closed(*sorted(vs,key=cmp_to_key(ep.compare_cnf),reverse=True))
            opts.extend([bare(r.randint(2,n)),row,closed(r.randint(1,b)),closed(old(r.randrange(3))),row])
        return r.choice(opts)
    z=[random_price(r,n,b,level-1,ordinary) for _ in range(r.randint(1,3))]
    return num(tuple(sorted(z,key=cmp_to_key(ep.compare_cnf),reverse=True)))


def data(N=1600,D=5,J=6,B=4):
    r=Random(11234)
    inputs=set()
    for i in range(N):
        g=random_price(r,J,B,r.randint(1,4))
        if g:inputs.add((r.randint(1,D),g))
    for d in range(1,D+1):
        seqs=[((),),((),()),((),(),()),((),(),(),()),((),),(((),),),old(0),(old(2),()),(old(3),old(1))]
        for v in seqs:
            q=closed(v)
            inputs.update((d,g)for g in (q,(q,()),(q,q),(q,bare(2)),((q,bare(3)),),(q,closed(1),bare(4)),((q,closed(1),bare(3),()),)))
    def compare(x,y):return x[0]-y[0] if x[0]!=y[0] else ep.compare_cnf(x[1],y[1])
    return sorted(inputs,key=cmp_to_key(compare))


def verify(N=1600):
    c=Counter();prev=[(),()]
    a=[translator(bt,check=False) for bt in [False,True]]
    width=0
    for d,g in data(N):
        both=[install(bt,d,g)for bt in [False,True]]
        width=max(width,len(both[0]))
        for bt,h in enumerate(both):
            bt=bool(bt)
            goal=(d,g)
            assert h>prev[bt],(bt,goal,h,prev[bt])
            prev[bt]=h
            assert project(bt,h)==goal,(bt,goal,h)
            if len(h)<=210:
                assert (op.pb.admits if bt else op.py.admits)(h),(bt,goal,h)
                assert sx.stable(bt,h)==(op.rightmost(g)!=bare(2).name),(bt,goal,h)
                assert sx.leaves(bt,h)==tuple(sx.epsilon(bt,k)for k in sorted(set(support(g))))
                c["native"]+=1
        if len(both[0])<=80:
            assert a[0].head(both[0])==both[1],(both,d,g)
            assert a[1].head(both[1])==both[0]
            c["two"]+=1
            if c["two"]%12==0:
                x=sx.crown(op.dc.decode(False,(both[0],)))
                y=op.dc.decode(True,(both[1],))
                assert a[0].value(x)==y and a[1].value(y)==x
                c["whole"]+=1
        c["all"]+=1
        markers={f for tag,f in ep.leaves(g)if tag and not f.n}
        if markers:c["activate"]+=1
        if len(markers)>1:c["different"]+=1
    print("max",width,flush=True)
    return c


def tall():
    c=Counter()
    for d in [2,15,44,83]:
        g=(closed((old(2),())),closed(2),closed(1),bare(5),old(0))
        h=install(False,d,g)
        b=install(True,d,g)
        assert project(False,h)==project(True,b)==(d,g)
        assert op.py.admits(h) and op.pb.admits(b)
        assert translator(False,check=False).head(h)==b
        c[d]+=1
    return c
def transport(N=600):
    if __package__:
        from . import template_replay as rp
    else:
        import template_replay as rp
    from full import weak_y as wy,template_promote_y as py
    c=Counter()
    class Audit(rp._Reader):
        tied=False
        def grow(self,k,fee,mark):
            q=rp._numbers(self.path[:k-3])
            label=(q[0],) if not fee.last else rp._prefix(self.path[:k-3],fee)+(q[2],)
            pre=(1,2)+tuple(self.out)+label
            bound=pre[:-1]+(pre[-1]+1,)
            step=wy.step(bound,1,check=False)
            super().grow(k,fee,mark)
            target=(1,2)+tuple(self.out)
            assert target==step[:len(target)] and len(target)<len(step)
            assert self.head()<=step[len(target)]
            c["copy"]+=1
            c["strict" if self.head()<step[len(target)] else "tied"]+=1
            c["bare" if not fee.last else "closed"]+=1
            was=not py.internal(bound)
            assert was==(self.tied and self.last==fee.last),(bound,step,target)
            self.last=fee.last
            if was:c["repeat"]+=1
            self.tied=self.head()==step[len(target)]
    for d,g in data(N,D=4,J=6,B=4):
        if not any(a and not v.n for a,v in ep.leaves(g)):continue
        h=install(False,d,g)
        if len(h)>165:continue
        assert Audit(d,h).run()==g
        c["items"]+=1
    return c



def special():
    from full import weak_y as wy
    from low.native_bt import _copy,bt_step
    def emit(bt,d,v):
        z=install(bt,d,Fee(v).word())
        if bt:return ((),)+_copy(z[1:],1,-1)
        return (1,2)+z
    c=Counter()
    for d in [1,2,4,9]:
        for v in [(),((),),((),()),(((),),),old(0),(old(0),old(0))]:
            for p in [(),(old(1),),((old(1),()),old(1))]:
                q=seq(v)+((),)
                a,b=[emit(bt,d,p+(q,)) for bt in [False,True]]
                for n in range(5):
                    u=p+(v,)*(n+1)
                    assert wy.step(a,n,check=False)==emit(False,d,u),(d,v,p,n)
                    assert bt_step(b,n+1+int(not p and not v))==emit(True,d,u),(d,v,p,n)
                    c["pairs"]+=1
    return c



def terminal(N=1600):
    c=Counter()
    for d,g in data(N):
        try:f=last_fee(g)
        except ValueError:continue
        if seq(f.last)[-1] or len(install(False,d,g))>110:continue
        for n in range(3):
            _,_,q,exact=branch(d,g,n)
            c["exact" if exact else "strict"]+=1
            c["overlap"]+=q>n+1+int(len(f.values)==1 and f.last==((),))
    return c


if __name__=="__main__":
    print(verify(),flush=True)
    print(tall())
    print(transport(1100))
    print(special())
    print(terminal())
