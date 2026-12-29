try:from .direct_shadow_root import *
except ImportError:from direct_shadow_root import *
from experimental import m_open as o
from functools import lru_cache
from low.native_bt import _word,_prefix
from full import grades as gr
from collections import Counter


@lru_cache(maxsize=1024)
def segment(v,n,x,s):
    T=v.btstep(n)[4:]
    return gr._move(T,lambda i:x+i-3 if i>=3 else s)


@lru_cache(maxsize=1024)
def whole(v,n,x):
    return gr._move(v.btstep(n)[1:],lambda i:i+x)


def inspect(v,n,f,st):
    P=tuple((k,())for k in v.prefix)
    C=P+(v.C,)
    def K(z):return o.named(z,v.D-1)
    def cap(z):return C+(o.named(z,v.d),)+((v.d,()),)*bool(v.d)+(bare,)
    def shape(z):return fp.at_bt(((),)+v.M(z),v.prefix)[1:]
    def walk(f,stack,depth):
        records=list(stack)
        for i,c in enumerate(f):
            x=len(records)
            after=next((j for j in range(i+1,len(f))if not f[j]or f[j][0][0]<x),len(f))
            T=f[i+1:after]
            P0=shape(x)
            assert T<=P0+gr._move(v.btstep(n)[3:],lambda i:i+x),(T,x,P0)
            L0=0
            while L0<n and len(T)>=(L0+1)*v.width and T[:(L0+1)*v.width]==whole(v,n,x)[:(L0+1)*v.width]:L0+=1
            warm=T>=P0
            if warm:assert T[:2]==P0
            W=();actor=[];reset=[];root=None
            for j,(s,h)in enumerate(c):
                W=o.add(W,gr.key(h,x))
                assert W<=cap(s),(s,x,W,cap(s))
                if W==cap(s):
                    assert j+1==len(c)
                    actor.append((s,1))
                old=records[s]
                if old['warm'] and old['W']<C:
                    if W>C:
                        assert c==shape(s)[0] and T==shape(s)[1:]
                        st['dummy']+=1
                    if W==C:
                        if j+1==len(c):
                            assert T<=segment(v,n,x,s),(s,x,T,segment(v,n,x,s))
                            st['active']+=1;root=s
                        else:
                            assert c==shape(s)[0] and T==shape(s)[1:]
                for q,b in old['actor']:
                    d0=records[q]
                    if d0['tag'] is None:continue
                    m=d0['tag']
                    upper=P+tuple((k,())if r<0 else o.named(m if not r else q,k)for k,r in v.W)
                    assert W<=upper,(q,b,x,m,W,upper)
                    if W==upper:
                        row=segment(v,n,q,m)
                        if b>=len(row):
                            assert False
                        tpl=row[b]
                        R=tuple((a,gr.key(u,x))for a,u in c[j+1:])
                        target=tuple((a if a!=q else q,gr.key(u,q+1+b))for a,u in tpl[len(P)+len(v.W):])
                        assert R<=target,(q,b,x,m,R,target)
                        if R==target:
                            if b<v.m:actor.append((q,b+1))
                            else:reset.append((q,m))
                        st['tie']+=1
                st['slots']+=1
            tag=None;moves=-1
            if T and T[0]==P0[0]:
                if len(T)>1 and T[1] and T[1][0][0]==x+1:
                    T1=T[1][len(P):]
                    if T1 and T1[0][1][0]==v.D-1 and T1[0][1][1] and len(T1[0][1][1][0])>1:
                        a=T1[0][1][1][0][1][0]
                        if a<x and T<=segment(v,n,x,a):
                            tag=a;moves=0
                            while moves<n and len(T)>=(moves+1)*v.width-3 and T[:(moves+1)*v.width-3]==segment(v,n,x,a)[:(moves+1)*v.width-3]:moves+=1
                            st['sessions']+=1
            if root is not None:assert moves<=records[root]['L0']
            for q,m in reset:
                assert L0<records[q]['moves'] and T<whole(v,n,x)[:records[q]['moves']*v.width],(v,q,x,m,T,records[q]['moves'])
                st['resets']+=1
            records.append(dict(T=T,W=W,tag=tag,L0=L0,moves=moves,warm=warm,actor=actor))
            for t,(j,T1)in c:
                if T1:walk(T1,records,depth+1)
    walk(f,[],0)


def test(N=150,seed=331):
    st=Counter();rng=Random(seed)
    for i in range(N):
        v=sample0(rng,4)
        if v.late:st['late']+=1
        if v.selfpaid:st['self']+=1
        for n in range(1,4):
            b=gr.decode(v.btstep(n));path=[]
            for k in range(45):
                if not b:break
                try:inspect(v,n,gr.encode(b,check=False),st)
                except:print(v,n,path,show_bt(b)[:600]);raise
                j=rng.choice((0,0,1,1,2,3));path.append(j)
                st['tables']+=1
                b=bt_step(b,j)
                l=len(tuple(_word(b)))
                if l>800:break
                if l>150 or l>24 and rng.randrange(10)==0:
                    m=rng.randrange(1,l);b=_prefix(b,m);path.append(-m)
        st['rows']+=1
    return st
if __name__=='__main__':print(test())
