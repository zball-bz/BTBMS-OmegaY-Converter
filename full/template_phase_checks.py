"""次数字母、强原子、实际支和大数例。"""
from __future__ import annotations
from collections import Counter
from random import Random
from functools import cmp_to_key
from full import grades
from low.native_bt import _copy
if __package__:
    from .template_phase import *
    from . import template_phase as tp
else:
    from template_phase import *
    import template_phase as tp


def row(r,d,n=3):
    vs=[(r.randrange(d),r.choice([(),(),((),),((),()),old(0),old(1)]))
        for _ in range(r.randint(0,n))]
    return high(*sorted(vs,key=cmp_to_key(cmp),reverse=True))


def draw(r,d,level,n=3):
    if not level or r.random()<.35:return row(r,d,n)
    return num(tuple(sorted([draw(r,d,level-1,n) if r.randrange(5) else r.choice([old(0),()])for _ in range(r.randint(1,3))],
                             key=cmp_to_key(ep.compare_cnf),reverse=True)))


def data(r,d,N,n=3,level=2):
    out={draw(r,d,level,n) for _ in range(N)}
    for t in [high((d-1,0)),high((d-1,1)),high((d-1,2),(d-1,0)),high((d-1,0),(0,0))]:
        out.update((t,(t,()),(t,t),((t,t),),(((t,t),),),(t,t,()),(t,bare(2)),(t,bare(3),())))
    return sorted((t for t in out if t and ep.valid_cnf(t)),key=cmp_to_key(ep.compare_cnf))


def trial(N=260,maxd=5):
    c=Counter();r=Random(2211)
    prev=[(),()]
    for d in range(1,maxd+1):
        for g in data(r,d,N):
            both=[install(bt,d,g)for bt in [False,True]]
            for bt,h in enumerate(both):
                bt=bool(bt)
                assert prev[bt]<h,(bt,d,g,h,prev[bt])
                prev[bt]=h
                assert project(bt,h)==(d,g)
                if len(h)<115:
                    assert (op.pb.admits if bt else op.py.admits)(h),(bt,d,g,h)
                    assert sx.stable(bt,h)==(op.rightmost(g)!=bare(2).name),(bt,d,g,h)
                    assert sx.leaves(bt,h)==tuple(sx.epsilon(bt,i)for i in sorted(set(support(g))))
                    c["native"]+=1
            q=compact(d,g)
            assert grades.decode(q)==place(d,g,True)
            assert read_compact(q)==(d,g)
            if len(both[0])<54 and c["all"]%15==0:
                y=sx.crown(op.dc.decode(False,(both[0],)))
                b=op.dc.decode(True,(both[1],))
                assert translator(False,check=False).value(y)==b
                assert translator(True,check=False).value(b)==y
                c["actual"]+=1
            c["all"]+=1
    return c


def steps(N=180):
    c=Counter();r=Random(882)
    for d in range(1,5):
        for g in data(r,d,N):
            try:f=last_fee(g)
            except ValueError:continue
            if seq(f.last[1])[-1] or len(install(False,d,g))>80:continue
            for n in (1,2,4):
                a,b,q,z=branch(d,g,n)
                c["exact" if z else "strict"]+=1
                c["positive"]+=bool(f.last[0])
    return c


def large():
    results=[]
    for d in (7,10,106,10**3,10**6,10**15,10**100):
        g=(high((d-1,2),(d-2,1),(1,0)),high((1,1)),bare(4))
        z=install(False,d,g)
        q=compact(d,g)
        assert project(False,z)==read_compact(q)==(d,g)
        if d>=10**6:
            t=op.py.st.BASE+z
            assert op.py.st._internal(t,*wy.packed(t,False))
        results.append((d,len(z),max(z).bit_length()))
    return results



def motion(N=190):
    r=Random(1844);c=Counter()
    class Check(Reader):
        previous=None
        def register(self,k,f,b):
            key=f.last
            p=self.path[:k-3]
            new=tp._slot(p,key[0])[2 if key[1] else 0]
            upper=(1,2)+tuple(self.out)+tp._selector(p,key)+(new+1,)
            z=wy.step(upper,1,check=False)
            super().register(k,f,b)
            a=(1,2)+tuple(self.out)
            assert z[:len(a)]==a,(z,a)
            assert self.head()<=z[len(a)]
            blocked=not op.py.internal(upper)
            assert blocked==(self.previous==key),(upper,self.previous,key)
            self.previous=key if self.head()==z[len(a)] else None
            c["shift"]+=1
            if blocked:c["exact continuation"]+=1
            c["positive"]+=key[0]>0
    for d in range(1,5):
        for g in data(r,d,N):
            if g==bare(2)or not any(a for a,_ in ep.leaves(g)):continue
            h=install(False,d,g)
            if len(h)>76:continue
            assert Check(d,h).run()==g
            c["items"]+=1
    return c


def roots(N=160):
    from experimental import root_levels as rl
    c=Counter();r=Random(701)
    for d in range(1,6):
        for f in set(row(r,d,4).name[1]for _ in range(N)):
            t=f.word()
            if not f.values:continue
            h=install(False,d,t)
            ks=tuple((k,op._restore(False,v))for k,v in f.values)
            if f.values[0]==NONE:ks=(NONE,)+ks
            y=rl.raw(((d,),ks))
            w=op.dc.encode(False,y)
            assert w==(h,),(d,f,w,h)
            c["same"]+=1
    return c


if __name__=="__main__":
    print(trial(),flush=True)
    print(steps(),flush=True)
    print(large())
    print(motion(),flush=True)
    print(roots(),flush=True)
