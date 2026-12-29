from __future__ import annotations
from collections import Counter
from random import Random
from functools import cmp_to_key
if __package__:
    from .template_recursive import *
else:
    from template_recursive import *


def sort(v):return tuple(sorted(v,key=cmp_to_key(ep.compare_cnf),reverse=True))


def term(r,d,level,n):
    def one():
        rows=[(r.randrange(d),r.choice([(),(),((),),((),()),old(0),old(1)]))for _ in range(r.randrange(n+1))]
        rows.sort(key=cmp_to_key(ph.cmp),reverse=True)
        if level and (not rows or rows[-1][0]>0) and r.random()<.8:
            k=r.randint(1,rows[-1][0] if rows else d)
            rows.append((k-1,term(r,k,level-1,n)))
        return Name(tuple(rows)).word()
    def value():
        return one() if r.random()<.75 else sort((one(),one()))
    return num(sort([value()]+[r.choice([(),old(0),value()])for _ in range(r.randrange(3))]))


def testdata(d,r,n):
    g={term(r,d,r.randint(1,2),r.choice([1,2,2,3]))for _ in range(n)}
    for k in range(1,d+1):
        for t in [A,(A,()),(A,A),bare(3),high((k-1,1)),high((k-1,2),(k-1,1))]:
            for i in range(4):
                t=high((k-1,t))
                g.update((t,(t,()),(t,t),(t,A),(t,bare(4)),((t,A),)))
    return sorted(g,key=cmp_to_key(ep.compare_cnf))


def run(N=260,maxd=4):
    c=Counter()
    r=Random(251)
    p=[(),()]
    maximum=0
    for d in range(1,maxd+1):
        for t in testdata(d,r,N):
            both=[install(bt,d,t)for bt in [False,True]]
            maximum=max(maximum,len(both[0]))
            for bt,h in enumerate(both):
                bt=bool(bt)
                if not p[bt]<h:raise ValueError(('order',bt,d,t,p[bt],h))
                p[bt]=h
                try:q=project(bt,h)
                except Exception as e:
                    print("read",bt,d,t,h,flush=True)
                    raise
                assert q==(d,t),(bt,d,t,h,q)
                if len(h)<=98:
                    assert (op.pb.admits if bt else op.py.admits)(h),(bt,d,t,h)
                    assert sx.leaves(bt,h)==tuple(sx.epsilon(bt,j) for j in sorted(set(support(t)))),(bt,d,t)
                    c['native']+=1
            if len(both[0])<=66:
                y,b=both
                assert sx.stable(False,y)==sx.stable(True,b),(d,t,both)
                if not sx.stable(False,y):
                    for bt in [True,False]:
                        try:z=translator(bt,check=False).head(both[bt])
                        except Exception:
                            print("self",d,t,both)
                            raise
                        assert z==both[not bt],(bt,d,t,h,z)
                    c['special']+=1
                if c['both']%31==0:
                    u=sx.crown(op.dc.decode(False,(y,)))
                    v=op.dc.decode(True,(b,))
                    assert translator(False,check=False).value(u)==v
                    assert translator(True,check=False).value(v)==u
                    c['whole']+=1
            c['both']+=1
        print(d,c,maximum,flush=True)
    return c,maximum



def motion(n=250):
    c=Counter()
    class Audit(Reader):
        def register(self,k,f,b):
            if len(self.out)>80:return super().register(k,f,b)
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
        for t in testdata(d,r,n):
            if t==A or not opened(t):continue
            h=install(False,d,t)
            if len(h)>320:continue
            assert Audit(d,h).body(False)==t
            c["items"]+=1
    return c


def steps(n=160):
    c=Counter()
    r=Random(1434)
    for d in [1,2,3,4]:
        for g in testdata(d,r,n):
            try:path=terminal(g)
            except ValueError:continue
            k,v=path[-1][1].last
            if seq(v)[-1] or len(install(False,d,g))>88:continue
            for i in (1,2,4):
                lo,hi,q,eq=branch(d,g,i)
                c["exact" if eq else "strict"]+=1
                if len(path)>1:c["nested"]+=1
    return c


def huge(d=10**100,n=16,verify=False):
    t=(high((d-2,2),(1,0)),high((0,A)),bare(4),old(0))
    for i in range(n):t=(high((d-1,t)),A)
    b=compact(d,t)
    h=install(False,d,t)
    assert read_compact(b)==project(False,h)==(d,t)
    if verify:
        y=(1,2)+h
        assert op.py.st._internal(y,*wy.packed(y,False))
    return len(h),max(h).bit_length()


if __name__=="__main__":
    run()
    print(motion(),flush=True)
    print(steps(),flush=True)
    print(huge())
