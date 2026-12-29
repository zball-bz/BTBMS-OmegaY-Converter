"""每个真实层和实际父的前缀费用、叶及紧接的计数。"""
try:from .dormant_copy import *
except ImportError:from dormant_copy import *
from low.native_bt import _word,_prefix


def inspect(v,n,f,st):
    d=v.d
    P=tuple((k,())for k in v.head)
    D=P+((d+1,()),)
    J0=gr.key(J(d,0),0)
    def cap(t):return P+(o.named(t,d),J0)
    def line(t,q,x,low=None):
        return tuple((q,(k,()))for k in v.head)+((q,K(d,x,t)),)+(((q,J(d,x)),) if low is None else ((q,(d,())),)*low)
    def walk(f,stack,layer):
        info=list(stack)
        for i,c in enumerate(f):
            x=len(info)
            after=next((k for k in range(i+1,len(f))if not f[k]or f[k][0][0]<x),len(f))
            T=f[i+1:after]
            W=()
            father=-1
            for j,(p,h)in enumerate(c):
                W=o.add(W,gr.key(h,x))
                assert W<=D
                depth,a,e,k=info[p]
                if depth==v.t:
                    assert W<=cap(p),(v,x,j,c,p,W,cap(p))
                    if W==cap(p):
                        assert j==len(c)-1
                        father=p
                        st['full']+=1
                        if c[0][0]!=p:st['switch']+=1
                        if layer:st['inside']+=1
                if a>=0:
                    assert W<=cap(a),(v,x,j,c,p,W,cap(a))
                    if W==cap(a):
                        assert j==len(c)-1 and c==line(a,p,x) and not T,(v,x,j,c,T)
                        st['leaf']+=1
                    else:
                        assert W<P+(o.named(a,d),)+((d,()),)*(k+1),(v,x,j,c,p,k,W)
                        st['low']+=1
                st['slots']+=1
            dep=info[c[-1][0]][0]+1 if W==D else 0
            assert dep<=v.t
            e=k=0
            if father>=0:
                pattern=tuple(line(father,x,x+1+j)for j in range(v.m-2))+(line(father,x,x+v.m-1,n),)
                assert T<=pattern,(v,x,father,pattern,T)
                while e<len(T)and T[e]==line(father,x,x+1+e):e+=1
                assert e<=v.m-2
                if e<len(T):
                    q=T[e]
                    y=line(father,x,x+1+e,0)
                    if q[:len(y)]==y:
                        while k<len(q)-len(y)and q[len(y)+k]==(x,(d,())):k+=1
                assert (e,k)<=(v.m-2,n),(e,k,v)
                if e and k:st['mixed']+=1
            info.append((dep,father,e,k))
            for p,(b,u)in c:
                if u:walk(u,info,layer+1)
    walk(f,(),0)


def test_profile(N=350,seed=426):
    st=Counter();rng=Random(seed)
    for i in range(N):
        d=rng.randrange(4);r=rng.randint(1,4);m=rng.randint(2,6)
        P=tuple(sorted((rng.randint(d+1,d+3)for _ in range(rng.randrange(3))),reverse=True))
        v=Leaf(P+(d+1,),r,m)
        try:
            for n in range(4):
                f=v.branch(n)
                path=[]
                for _ in range(40):
                    if not f:break
                    inspect(v,n,f,st)
                    st['tables']+=1
                    j=rng.choice((0,0,1,1,2,3))
                    path.append(j)
                    x=bt_step(gr.decode(f),j)
                    k=len(tuple(_word(x)))
                    if k>1200:break
                    if k>190 or k>21 and rng.randrange(20)==0:
                        l=rng.randint(1,k-1);path.append(-l)
                        x=_prefix(x,l)
                    f=gr.encode(x,check=False)
        except:print(v,n,path,show_bt(gr.decode(f))[:800],flush=True);raise
        st['rows']+=1
    return st

if __name__=='__main__':print(test_profile())
