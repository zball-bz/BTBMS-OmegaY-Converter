"""两个直接号，高额第二根以后再有任意递降的旧格。"""
from experimental.constant_path import Ribbon,w,gr,plus
from experimental import m_open as o
from experimental.fan import L,K,opt,bare
from experimental.fan_drop import bill
from collections import Counter
from random import Random
from low.native_bt import _prefix,_word,bt_step,show_bt

def data(r):
 q=r.q
 P=r.levels
 if q!=r.r or q<1 or not P[-2]:raise ValueError('须以两个直接位置起段')
 if not P[-1] and any(not d for d in P[:-1]):raise ValueError('多于一个直接零')
 if len(r.s)<=q+1:raise ValueError('缺用户')
 for i in range(q+1,len(r.s)):
    h=r.s[i]
    if not h or not h<r.s[q-1] or h[0]!=r.s[q-1][0] or w.root(h)>=i:raise ValueError('下行格须为严格延长且用早号')
 return r.fees[q:]

def predict(r):
 fees=data(r);T=[()]
 rename=lambda i:i-r.q if i>=r.q else 0
 for j,f in enumerate(fees):
    t=bill(tuple((k,rename(i)if i>=0 else i)for k,i in f),j,j+1)
    if j:
        extra=gr.rest(T[-1],j,t,j+1)
        t+=gr._move((extra,),lambda z:z+int(z>=j))[0]
    T.append(t)
 return tuple(T)

def options(s):
    n=len(s)
    def go(h,j,deg):
        for a in range(j,n):
            if s[a]<h:continue
            for k in range(deg):
                t=plus(h,a,k)
                if t<=s[-1]:
                    yield t
                yield from go(t,a+1,k)
    head=s[0]
    return list(go(head,1,w.degree(head)))

def sample(rng,D=5,m=7):
    d=rng.randint(1,D);t=rng.randint(0,d)
    s=(plus((),0,d),plus((),1,t))
    a=rng.randint(1,m)
    for _ in range(a):
        X=options(s)
        s+=(rng.choice(X),)
    P=tuple(sorted((rng.randint(d,d+2)for i in range(rng.randrange(3))),reverse=True))
    return Ribbon(tuple(plus((),i,h)for i,h in enumerate(P))+tuple(w.moved(h,0,len(P))for h in s))

def check(r,n,f,st):
    p=r.q; vals=data(r);m=len(vals)-1
    model=gr.step(r.form(),n)[1:]
    def walk(f,prior):
        arr=list(prior)
        for i,col in enumerate(f):
            x=len(arr);end=next((k for k in range(i+1,len(f))if not f[k]or f[k][0][0]<x),len(f))
            T=f[i+1:end]
            template=gr._move(model,lambda i:i+x)
            assert T<=template,(x,T,template)
            count=0
            while count<n and len(T)>=(count+1)*(m+1)and T[:(count+1)*(m+1)]==template[:(count+1)*(m+1)]:count+=1
            def price(h,chain):return tuple((d,())if v<0 else o.named(chain[v-p],d)for d,v in h)
            W=();actors=[]
            for j,(u,h)in enumerate(col):
                W=o.add(W,gr.key(h,x))
                upper=price(vals[0],(u,))
                assert W<=upper,(x,u,W,upper)
                if W==upper:
                    assert j+1==len(col)
                    actors.append((u,x))
                for chain in arr[u][0]:
                    d=len(chain)-1
                    cap=price(vals[d],chain)
                    assert W<=cap,(x,u,W,cap,chain)
                    if W==cap:
                        st['eq']+=1
                        h0=chain[0]
                        gauge=model[d]
                        target=tuple((chain[s],gr.key(gr._move(((((s,h),)),),lambda i:chain[i] if i<=d else x+i-d-1)[0][0][1],x))for s,h in gauge[len(vals[d]):])
                        actual=tuple((s,gr.key(k,x))for s,k in col[j+1:])
                        assert actual<=target,(x,u,d,actual,target)
                        if actual==target:
                            if d<m:actors.append(chain+(x,))
                            else:
                                assert count<arr[h0][1]
                                st['reset']+=1
                st['slots']+=1
            arr.append((actors,count))
            for u,(k,r0)in col:
                if r0:walk(r0,arr)
    walk(f,[])

def test(N=360,seed=667):
    rng=Random(seed);st=Counter()
    for j in range(N):
        v=sample(rng)
        try:
            assert v.form()==predict(v)
            y,b=v.terms()
            assert Ribbon.from_y(y)==v
            for n in range(1,3):
                b=bt_step(v.bt(),n)
                for step in range(26):
                    if not b:break
                    check(v,n,gr.encode(b,check=False),st)
                    a=rng.choice((0,0,1,1,2,3))
                    b=bt_step(b,a);l=len(tuple(_word(b)))
                    if l>750:break
                    if l>170 or l>24 and rng.randrange(10)==0:b=_prefix(b,rng.randrange(1,l))
                    st['tables']+=1
            st['words']+=1
        except:print(v,v.y(),show_bt(v.bt()));raise
    return st
if __name__=='__main__':print(test())

def checkports(r,stats):
    from full import raw_steps as raw
    full=r.table()
    a=raw.step(full,5)
    q=r.q
    p=q-1
    H=r.s[p]
    Q=r.s[q]
    m=len(r.s)-q-1
    for i in range(1,m+1):
        g=q+i
        h=r.s[g]
        b=len(a)-1
        assert a[b][g]==h
        T=raw.cap(a,g,h,1)
        assert T[b][q]==Q and T[b][p]==H
        for j in range(q+1,g):assert T[b][j]==r.s[j]
        t=len(T)-1
        assert T[t][b]
        M=raw.cap(T,q,Q,3,b)
        gap=t-q
        for j in range(3):
            x=q+gap*j;end=x+gap
            for k in range(q+1,g):
                assert M[end][k+j*gap]==w.moved(r.s[k],q,j*gap)
                stats['transfers']+=1
            assert M[end][p]==H and M[end][x]==(plus((),x,r.levels[-1]-1)if r.levels[-1]else H)
            stats['pulses']+=1
        for h0 in r.s[g+1:]:
            for j,(_,a0,k0)in enumerate(h0[:-1]):
                if a0==g:
                    H0=h0[:j]+(w.END,)
                    assert h>=H0 and h>plus(H0,g,0)
                    stats['inner']+=1

def ports(N=80,seed=941):
    rng=Random(seed);stats=Counter()
    for _ in range(N):
        r=sample(rng,4,5);checkports(r,stats)
        assert Ribbon.from_bt(r.bt())==r
        stats['rows']+=1
    return stats

def read(t,bt=False):
    z=Ribbon.from_bt(t)if bt else Ribbon.from_y(t)
    if z is None:raise ValueError('非公用地址表达')
    data(z)
    if z.at(bt)!=tuple(t):raise ValueError('并非规定的实词')
    return z

def to_bt(t):return read(t).bt()
def to_y(t):return read(t,True).y()
