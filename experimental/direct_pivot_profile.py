"""各层实际用户的满额、后段及份数。"""
try:from .direct_pivot import *
except ImportError:from direct_pivot import *
from experimental import m_open as o
from low.native_bt import _word,_prefix,bt_step

def inspect(v,n,f,st):
    P=tuple((k,())for k in v.prefix)
    C=P+(v.C,)
    def cap(z):return C+(o.named(z,v.d),)+((v.d,()),)*bool(v.d)+(bare,)
    def model(s):return gr._move(top,lambda i:s+i)
    top=v.btstep(n)[1:]
    def walk(f,stack):
        nodes=list(stack)
        for i,c in enumerate(f):
            x=len(nodes)
            end=next((j for j in range(i+1,len(f))if not f[j]or f[j][0][0]<x),len(f))
            T=f[i+1:end]
            expected=model(x)
            assert T<=expected,(x,T,expected)
            count=0
            while count<n and len(T)>=(count+1)*v.width and T[:(count+1)*v.width]==expected[:(count+1)*v.width]:count+=1
            W=();actor=[];renew=[]
            for j,(p,h)in enumerate(c):
                W=o.add(W,gr.key(h,x))
                assert W<=cap(p)
                if W==cap(p):
                    assert j+1==len(c)
                    actor.append((p,1))
                for z,k in nodes[p]['actor']:
                    upper=P+tuple((d,())if r<0 else o.named(z,d) for d,r in v.W)
                    assert W<=upper,(x,z,k,p,W,upper)
                    if W==upper:
                        row=model(z)[k]
                        R=tuple((a,gr.key(u,x))for a,u in c[j+1:])
                        target=tuple((a,gr.key(u,z+1+k))for a,u in row[len(P)+len(v.W):])
                        assert R<=target,(x,k,z,R,target)
                        if R==target:
                            if k<v.m:actor.append((z,k+1))
                            else:renew.append(z)
                        st['equal']+=1
                st['slots']+=1
            for z in renew:
                assert count<nodes[z]['count'] and T<expected[:v.width*nodes[z]['count']]
                st['reset']+=1
            nodes.append(dict(T=T,actor=actor,count=count))
            for p,(_,t)in c:
                if t:walk(t,nodes)
    walk(f,[])

def test(N=175,seed=783):
    st=Counter();rng=Random(seed)
    for i in range(N):
        v=sample(rng,4)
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
