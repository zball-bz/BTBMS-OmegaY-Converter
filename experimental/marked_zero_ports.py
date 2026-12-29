"""全零带标支的真实访问及释放。所有选位均用原词物理号。"""
from collections import Counter
from full import weak_y as y
from .dormant_diagonal import Tag
from .ledge_v_port import _lower,_run


def A(p,d=0):
    return y.extend((),p,d)


def leaves(cols,x,b,d):
    for i in range(b):
        assert cols[x+i+1]==cols[x]+(A(x,d+1),)+((),)*i


def visit(word,sites,qi,ui,h,b,d,checks):
    q,u,end=sites[qi],sites[ui],sites[-1]
    assert q<=u<end
    old,profile=y._unpack(word[:end+1],True)
    assert h<=old[end][q]and profile[q].floor(h)==h
    z=_lower(word[:end+1],q,end,h)
    out=_run(z,1)
    cols=y._unpack(out,True)[0]
    assert out<word
    w=end-q
    def f(i):return i+w if i>=q else i
    assert cols[:end]==old[:end]
    for x in range(end):
        for k in range(x):
            assert cols[f(x)][f(k)]==y.moved(old[x][k],q,w)
            checks['inside']+=1
        cap=profile[x].floor(h,strict=True)
        assert min(old[end][x],cap)==min(cols[f(q)][x],cap)
        checks['lower']+=1
    for x in sites[:-1]:
        leaves(cols,x,b,d)
        leaves(cols,f(x),b,d)
    assert f(q)==end
    checks['max_length']=max(checks['max_length'],len(out))
    checks['visits']+=1
    return out,tuple(f(x)for x in sites[:ui+1])


def release(word,sites,k,b,d,checks):
    assert b>0
    z=sites[-1]
    old=y._unpack(word,True)[0]
    leaves(old,z,b,d)
    out=_run(word[:z+b+1],k)
    cols=y._unpack(out,True)[0]
    assert out<word
    xs=tuple(z+i*b for i in range(k+1))
    assert len(out)==xs[-1]+b
    for i,x in enumerate(xs):
        assert cols[x][:z]==old[z]
        leaves(cols,x,b-1,d)
        for q in xs[:i]:
            assert cols[x][q]==A(q,d)
            checks['full']+=1
    checks['releases']+=1
    checks['max_length']=max(checks['max_length'],len(out))
    return out,xs


def probe(n,r,d,counter):
    m=n-2
    t=Tag(d,r,(0,)*n)
    v=t.y()
    word=y.step(v,7)
    sites=tuple(range((m+1)*(r+1),len(word),r+1))
    assert len(sites)==8
    for j in range(m+1):
        visit(word,sites,2,2,A((r+1)*j),r,d,counter)
        visit(word,sites,2,5,A((r+1)*j),r,d,counter)
    word,sites=visit(word,sites,3,6,A(0),r,d,counter)
    for b in reversed(range(1,r+1)):
        word,sites=release(word,sites,6,b,d,counter)
        if b>1:
            word,sites=visit(word,sites,3,5,A(sites[3],d),b-1,d,counter)
    h=A(sites[0],d)
    for j in range(min(4,d+1)):
        if j:h=y.extend(h,sites[j],d-j)
        visit(word,sites,4,5,h,0,d,counter)
    visit(word,sites,2,2,A(0),0,d,counter)
    a=sites[-1]
    up=_lower(word[:a+1],sites[1],a,A(r+1))
    out=_run(up,3)
    cols=y._unpack(out,True)[0]
    for j in range(3):
        k=a+j*(a-sites[1])
        assert all(cols[k][x]for x in sites[:-1])
        assert all(cols[k][a+i*(a-sites[1])]for i in range(j))
    counter['multi']+=1
    counter['max_length']=max(counter['max_length'],len(out))


def test(n=5,r=2,d=3):
    result=Counter()
    for i in range(3,n+1):
        for j in range(1,r+1):
            for t in range(1,d+1):
                probe(i,j,t,result)
    print(dict(result))


if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))
