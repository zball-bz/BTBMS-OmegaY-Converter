"""将较早用户的实际副本投影成多个任意薄分量，保留见证以前的前缀。"""
from collections import Counter
from full import weak_y as w
from experimental.m_packets import cap,zero
from experimental.pure_cover import channel,signature
if __package__:
    from .m_payload import Frame
else:
    from m_payload import Frame


def image(h,f):
    v=()
    for j,k in w.pairs(h):v=w.extend(v,f[j],k)
    return v


def check(target,whole,f):
    a=w.encode(target,check=False)
    b=w.encode(whole,check=False)
    assert len(f)==len(a) and all(i<j for i,j in zip(f,f[1:]))
    count=0
    for x,c in enumerate(a):
        for i,h in enumerate(c):
            if not h:continue
            assert b[f[x]][f[i]]>=image(h,f),(x,i,h,b[f[x]][f[i]])
            count+=1
    return count


def pack(u,p,q,d,T):
    """u 以主点 q 结束。接入一个用户包，再接下一主点。"""
    H=signature(d,p)
    a,ps=w.packed(u,check=False)
    assert len(a)==q+1
    assert not any(h>H for h in a[q])
    gcol=a[q]+(H,)
    v=w.decode(a+(gcol,),check=True)
    h=channel(d,p,q,1)
    tcol=tuple(min(row,ps[i].floor(h))for i,row in enumerate(a[q]))+(h,zero)
    temp=w.decode(a+(gcol,tcol),check=True)
    head=temp[-1]-1
    before=v+tuple(k+head for k in T)
    out=w.step(before+(head+1,),1,check=False)
    assert out[len(before)]==head
    return out[:len(before)+1]


def project(a,T,fired):
    """取 T_i 及末一份标签的若干独立副本。fired 选早组标根。"""
    assert fired<a.number
    p=len(a.P)+1
    q=p+a.copies+3*fired
    g=q+1;t=g+1
    h=channel(a.d,p,q,1);H=signature(a.d,p)
    F=T[:-1]+(T[-1]+(1,),)
    source=w.step(a.raw(F),3,check=False)
    start=p+a.copies+3*a.number
    starts=[]
    for i,x in enumerate(T):
        starts.append(start+2)
        start+=2+len(x)
    y=source[:start+1]
    b=len(y)-1
    count=max(t.count(1)for t in T)
    stride=b-t
    xx=cap(y,t,zero,count)[:t+count*stride+1]
    q1=len(xx)-1;gap=q1-q
    packets=tuple(range(len(T)))+(len(T)-1,)*2
    whole=cap(xx,q,h,len(packets)+1)
    slot=q1+len(packets)*gap
    whole=whole[:slot+1]
    mat=w.encode(whole[:q1+1],check=False)
    target=w.decode(mat,check=True)
    f=list(range(q1+1))
    for j,idx in enumerate(packets):
        qx=len(target)-1
        target=pack(target,p,qx,a.d,T[idx])
        shift=(j+1)*gap
        f.append(g+shift)
        root=-1
        for u,v in enumerate(T[idx]):
            if v==1:
                root+=1
                f.append(t+root*stride+shift)
            else:
                f.append(starts[idx]+u+root*stride+shift)
        f.append(q1+shift)
    return check(target,whole,f),len(whole),len(target)


def test():
    c=Counter()
    for P,d,r in [((),0,1),((),1,2),((2,),1,1),((1,),0,2),((2,1),0,1)]:
        for k in [1,2]:
            a=Frame(P+(d+1,),r,k)
            for m in [((1,),),((1,2,3,1),(1,2)), ((1,2,6,9,11), (1,2,4,1,1),(1,2,1)),((1,1),())]:
                for focus in range(k):
                    h,y,z=project(a,m,focus)
                    c['paths']+=1;c['entries']+=h;c['max']=max(c['max'],y)
    return c


if __name__=="__main__":print(test())
