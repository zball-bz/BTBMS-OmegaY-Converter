"""检查末次零情况下各层的 C、满 C0 和收费复位接口。"""
try:from .direct_zero import *
except ImportError:from direct_zero import *
from experimental import m_open as o
from low.native_bt import _word,_prefix

def inspect(z,n,f,st):
 v=z.base
 C=(v.C,);F=C+(bare,)
 hot0=isinstance(v,hot.Hot) and not isinstance(v,seam.Line)
 m=v.m if hot0 else 1
 level=f
 def scan(f,stack):
    arr=list(stack)
    for i,c0 in enumerate(f):
        x=len(arr)
        j=next((k for k in range(i+1,len(f))if not f[k]or f[k][0][0]<x),len(f))
        T=f[i+1:j]
        W=();roles=[]
        for k,(p,h) in enumerate(c0):
            W=o.add(W,gr.key(h,x))
            assert W<=F
            if W==F:
                assert k+1==len(c0)
                roles.append((p,1))
                st['full']+=1
            for root,j0 in arr[p][0]:
                assert W<=C
                st['users']+=1
                if W==C:
                    assert hot0 and j0<=m
                    if k+1<len(c0):
                        assert j0<m and c0[k+1:]==((root,bare),)
                        roles.append((root,j0+1))
                        st['chain']+=1
            if W==C and arr[p][1]<=C and k+1<len(c0):assert c0[k+1:]==((p,bare),)
            st['slots']+=1
        arr.append((roles,W))
        for p,(_,t)in c0:
            if t:scan(t,arr)
 scan(f,[])

def run(N=330,M=4,seed=525):
 st=Counter();rng=Random(seed)
 for _ in range(N):
    D=rng.randint(1,M)
    j=upper(D)-1 if rng.randrange(9)==0 else rng.randint(first(D)+2,upper(D)-1)
    x=Entry(D,j);v=x.issue(rng.randint(1,5))
    for n in range(1,4):
        b0=gr.decode(v.btstep(n));path=[]
        for k in range(40):
            if not b0:break
            try:inspect(v,n,gr.encode(b0,check=False),st)
            except:print(v,v.y(),path,show_bt(b0)[:550]);raise
            j=rng.choice((0,0,1,1,2,3));path.append(j);st['tables']+=1
            b0=bt_step(b0,j)
            l=len(tuple(_word(b0)))
            if l>850:break
            if l>150 or l>24 and rng.randrange(10)==0:
                m=rng.randrange(1,l);b0=_prefix(b0,m);path.append(-m)
 return st
if __name__=='__main__':print(run())
