"""Independent stress family for original-row exits. Arbitrary t detects exactly rises."""
from full import weak_y as w
from experimental import graded_letters as g, graded_first_local as loc, physical_reverse_checks as rev
from collections import Counter
from low.native_bt import show_bt

def native(D,t):
    assert D>=1 and t and D>max(t)>=min(t)>=0
    P=w.extend((),2,D)
    col=(g.L,g.B,P)
    A=[(),(g.L,),(g.L,g.B),col]
    for j in t:
        col+=(w.extend((),2,j),)
        A.append(col)
    return tuple(A)

def physical(D,t):
    out=[()]
    for i in range(1,len(t)+2):
        P=t[:i-1]
        L=lambda k: (((i,()),(i,())),)*k
        K=L(D-1)+(((i,()),(0,())),)
        row=((i-1,K),)
        hi=0
        for j in reversed(range(1,i)):
            v=P[j-1]
            if v>hi:
                row+=((j,L(v)),)
                hi=v
        if hi<D-1:
            row+=((0,L(D-1)),)
        row+=((0,()),)
        out.append(row)
    return tuple(out)

def check(D,t,out=False):
    c=Counter()
    A=native(D,t)
    T=physical(D,t)
    y=w.decode(A,check=False)
    assert w.encode(y,check=False)==A
    F=g.get(False)
    H=g.yread(y[2:])
    Z=g._decode(g.bwrite(tuple(F.tree(z,0) for z in H)))
    assert Z==T,(D,t,'expected',show_bt(T),'actual',show_bt(Z))
    assert g.ywrite(H)==y[2:]
    assert g.deflate(T)==T
    assert g.inflate(T)==T
    for v,stack in rev.cells(T):
        rev.b_test(v,stack,c)
    i=next((j for j in range(1,len(t)) if t[j]>t[j-1]),None)
    good=i is None
    assert g.bt_standard(T)==good
    assert loc.good(y,2)==good
    if not good:
        X=i+4
        _,bounds=loc.active(y,X)
        d,neg,B,q,z=min(u for u in bounds if y[X]>u[2])
        assert d==1 and z==X-1 and q==X-2
        loc.audit(y[2:],q,z,X,c)
        assert c['row']==1
    try:
        rev.scan(T, c)
        assert good
    except rev.Outside as e:
        assert not good
        c['refused '+str(e.args[0])]+=1
    c['accepted' if good else 'rejected']+=1
    if out:
        print(D,t,y,c)
    return c

if __name__=='__main__':
    from random import Random
    rng=Random(63177)
    c=Counter()
    for D,t in [(2,(0,1)),(5,(1,2)),(7,(5,3,3,3,1,2)),(4,(3,1,2,0)),(3,(2,2,2)),(12,(3,2,1,2,4,0)),(25,(2,2,2,2,2,2,2,2,2,4,1)),(49,(0,0,0,0,0,1))]:
        c+=check(D,t,True)
    print(c)
