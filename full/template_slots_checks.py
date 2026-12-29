"""多槽真项的独立复核。"""
from __future__ import annotations
from collections import Counter
from functools import cmp_to_key
from random import Random
from itertools import combinations_with_replacement
if __package__:
    from .template_slots import *
else:
    from template_slots import *


def sort(v):return num(tuple(sorted(v,key=cmp_to_key(ep.compare_cnf),reverse=True)))


def mix(r,alphabet,n=2):
    if not n or r.randrange(2):return r.choice(alphabet)
    items=[r.choice(alphabet)]
    for _ in range(r.randint(1,2)):
        items.append(mix(r,alphabet,n-1) if r.randrange(3) else r.choice([(),old(r.randrange(3))]))
    return sort(items)


def table(r,d,n):
    vals=[A,bare(3),bare(4),high((0,1)),high((0,A)),high((0,(A,())))]
    vals+=[high((j,A))for j in range(1,d)]+[high((j,1))for j in range(1,d)]
    for i in range(n):
        charges=[]
        for _ in range(r.randint(2,3)):
            k=r.randrange(d)
            v=mix(r,vals,1)if r.random()<.75 else r.choice([(),(),((),),old(0)])
            charges.append((k,v))
        f=Name(tuple(sorted(charges,key=cmp_to_key(ph.cmp),reverse=True)))
        if any(a and g>=f for _,u in f.values for a,g in ep.leaves(u)):continue
        vals.append(f.word())
    return vals


def data(r,d,n):
    terms=set()
    for j in range(n):
        vals=table(r,d,r.randint(4,13))
        terms.add(vals[-1]);terms.add(mix(r,vals,1))
    for D in range(d):
        h=high((D,(A,())),(D,A),(D,1),NONE)
        terms.update((h,(h,h),(h,A),((h,h),)))
    return sorted(terms,key=cmp_to_key(ep.compare_cnf))


def verify(rseed=412,n=180,maxd=4):
    r=Random(rseed);c=Counter()
    p=[(),()]
    top=0
    for d in range(1,maxd+1):
        for t in data(r,d,n):
            try:
                pair=[install(bt,d,t) for bt in [False,True]]
                top=max(top,len(pair[0]))
                for bt,h in enumerate(pair):
                    bt=bool(bt)
                    assert h>p[bt],(bt,d,t,p[bt],h)
                    p[bt]=h
                    assert project(bt,h)==(d,t),(bt,d,t,h,project(bt,h))
                    if len(h)<=105:
                        assert (op.pb.admits if bt else op.py.admits)(h)
                        assert sx.leaves(bt,h)==tuple(sx.epsilon(bt,j) for j in sorted(set(support(t))))
                        c['native']+=1
                if len(pair[0])<=78:
                    assert sx.stable(False,pair[0])==sx.stable(True,pair[1])
                    if not sx.stable(False,pair[0]):
                        for bt in [False,True]:assert translator(bt,check=False).head(pair[bt])==pair[not bt]
                        c['special']+=1
                    if c["both"]%25==0:
                        y=sx.crown(op.dc.decode(False,(pair[0],)))
                        b=op.dc.decode(True,(pair[1],))
                        assert translator(False,check=False).value(y)==b
                        assert translator(True,check=False).value(b)==y
                        c['whole']+=1
                assert read_compact(compact(d,t))==(d,t)
            except Exception:
                print('error',d,t,pair[0],flush=True);raise
            c["both"]+=1
            if any(a and sum(opened(w)for _,w in f.values)>=2 for a,f in ep.leaves(t)):c["multiple"]+=1
        print(d,c,top,flush=True)
    return c,top


def motion(n=100):
    c=Counter()
    class Audit(Reader):
        def register(self,k,f,b):
            if len(self.out)>100:return super().register(k,f,b)
            d,v=f.last
            p=self.path[:k-3]
            u=ph._slot(p,d)[2 if v else 0]
            H=(1,2)+tuple(self.out)+ph._selector(p,f.last)+(u+1,)
            image=wy.step(H,1,check=False)
            super().register(k,f,b)
            g=(1,2)+tuple(self.out)
            assert g==image[:len(g)],(f,H,g,image)
            assert self.head()<=image[len(g)]
            c["moves"]+=1
    r=Random(7901)
    for d in [1,2,3,4]:
        for t in data(r,d,n):
            if t==A or not opened(t):continue
            h=install(False,d,t)
            if len(h)>330:continue
            assert Audit(d,h).body(False)==t
            c["items"]+=1
    return c


def steps(n=200):
    c=Counter();r=Random(873)
    for d in range(1,5):
        terms=set(data(r,d,n))
        for D in range(d):
            for k in range(D+1):
                for v in [((),),((),()),(old(1),())]:
                    terms.add(high((D,(A,A)),(k,v)))
                    terms.add(high((D,A),(k,v)))
        for g in terms:
            try:path=tr.terminal(g)
            except ValueError:continue
            f=path[-1][1]
            k,v=f.last
            if seq(v)[-1] or len(install(False,d,g))>95:continue
            for i in (1,2,3):
                try:lo,hi,q,eq=branch(d,g,i)
                except Exception:
                    print('unexpected',d,g,i)
                    raise
                c["exact" if eq else "strict"]+=1
                if any(opened(w)for _,w in f.values):c["late"]+=1
                if len(path)>1:c["nested"]+=1
    return c


def huge(d=10**100,n=10,verify=False):
    t=(high((d-2,(A,A)),(d-2,A),(1,0),(0,2)),high((0,A)),bare(4),old(0))
    for i in range(n):t=(high((d-1,t),(d-1,A),(d-2,1)),A)
    b=compact(d,t)
    h=install(False,d,t)
    assert read_compact(b)==project(False,h)==(d,t)
    if verify:
        q=(1,2)+h
        assert op.py.st._internal(q,*wy.packed(q,False))
    return len(h),max(h).bit_length()


if __name__=="__main__":
    verify()
    print(motion())
    print(steps(),flush=True)
    print(huge(),flush=True)
