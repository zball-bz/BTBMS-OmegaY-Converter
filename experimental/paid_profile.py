"""第四位出价。在真实 BT 下降上检查首列余段、可保留的后体和回到旧位的次数。"""
from __future__ import annotations
from collections import Counter
from random import Random
from functools import lru_cache
from .paid_four_cover import choices,Task,B,gr,o
from .sibling_checks import body
from low.native_bt import bt_step,_prefix,_word

@lru_cache(maxsize=7000)
def arm(v,n):
    return gr.step(v.f,n)

@lru_cache(maxsize=30000)
def tail(v,n,labels):
    # labels 中最后的号是当前起点，沿同层记录读真号。
    x=len(labels)-1
    return gr._move(arm(v,n)[x+1:],lambda i:labels[i] if i<=x else labels[-1]+i-x)

def count(v,n,labels,T):
    assert T<=tail(v,n,labels),(labels,n,T,tail(v,n,labels))
    while n and T<=tail(v,n-1,labels):n-=1
    return n

def bound(v,n,labels,x):
    head=tail(v,n,labels)
    if not head:return (),()
    r=len(labels)-1
    first=head[0]
    left=tuple((p,h)for p,h in first if p==labels[-1])
    assert left and first[:len(left)]==left
    e=gr.strength(left,labels[-1]+1)
    more=gr._move((first[len(left):],),lambda j:j if j<=labels[-1] else j+x-labels[-1]-1)[0]
    return e,more

def audit(v,n,st):
    m=len(v.f)-2
    last=v.f[-1][-1][1]==B
    def layer(f,pre):
        low=len(pre)
        stack=list(pre)
        for i,c in enumerate(f):
            x=low+i
            T=body(f,i,low)
            states={(x,):count(v,n,(x,),T)}
            stack.append(states)
            st['position']+=1
            W=()
            for j,(p,h)in enumerate(c):
                W=o.add(W,gr.key(h,x))
                st['slot']+=1
                assert W<=v.relocate(v.G,p,p),(x,p,W,v.G)
                if j+1<len(c)and c[j+1][0]==p:pass
                else:
                    for labels,M in stack[p].items():
                        r=len(labels)-1
                        Q,res=bound(v,M,labels,x)
                        if not Q:
                            assert W<=((0,()),)*2,(p,x,W)
                            continue
                        assert W<=Q,(W,Q,labels,M,c)
                        if W!=Q:continue
                        suffix=c[j+1:]
                        assert suffix<=res,(v,n,labels,M,c,j,res)
                        if suffix!=res:
                            st['partial']+=1
                            continue
                        if r<m:
                            extended=labels+(x,)
                            nd=count(v,M,extended,T)
                            states[extended]=nd
                            st['sat_g' if not r else 'sat_z']+=1
                        elif last:
                            assert M
                            extended=labels[:v.s]+(x,)
                            nd=count(v,M-1,extended,T)
                            states[extended]=nd
                            st['drop']+=1
                            if x>p+1:st['indirect']+=1
                        else:
                            assert not T
                            st['stop']+=1
                if h[1]:layer(h[1],stack)
    return layer

def run(a=4,N=1,L=30,seed=8762):
    r=Random(seed)
    st=Counter()
    for v in choices(a,N,seed):
        for n in range(1,4):
            path=[n]
            b=bt_step(v.bt(),n)
            assert arm(v,n)==gr.encode(b)
            check=audit(v,n,st)
            for i in range(L):
                if not b:break
                f=gr.encode(b,check=False)
                try:check(f,())
                except:
                    print("bad",v,v.fam,v.z.spec,path,gr.format_compact(f)[:600],flush=True)
                    raise
                st['tables']+=1
                j=r.choice((0,0,1,1,2,3));path.append(j)
                b=bt_step(b,j)
                ln=len(tuple(_word(b)))
                if ln>350 or ln>19 and r.random()<.12:
                    b=_prefix(b,r.randint(10,min(ln,178)))
            st['branches']+=1
        st['folded'if v.folded else 'visible']+=1
    print(a,st,flush=True)
if __name__=='__main__':
    import sys
    run(*map(int,sys.argv[1:]))

