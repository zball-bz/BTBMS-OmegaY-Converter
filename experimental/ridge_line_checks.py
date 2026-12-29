"""首复制点的分叉、成对独立组以及两边实际真支。"""
from __future__ import annotations
from random import Random
from collections import Counter
from low.native_bt import _word,_prefix,bt_step
from full import weak_y as w,grades as gr
from full.embedding import bt_standard
from .ridge_line import RidgeLine,RepeatBlocks,receipt
from .ridge_line_cover import values
from .fork_rows_cover import o,word
from .dormant_copy import J

def remap(c,sub):return gr._move((c,),sub)[0]

def inspect(z,n,f,cnt):
    T=gr.step(z.form(),n)[1:]
    v=z.local
    d=v.d
    J0=gr.key(J(d,0),0)
    def walk(row,old):
        st=list(old)
        for off,c in enumerate(row):
            x=len(st)
            end=next((k for k in range(off+1,len(row))if not row[k] or row[k][0][0]<x),len(row))
            body=row[off+1:end]
            top=gr._move(T,lambda i:x+i)
            assert body<=top
            m=0
            if v.plus:
                while m<n and body>=top[:2*m+2]:m+=1
                assert body[:2*m]==top[:2*m]
            st.append([m,None])
            W=()
            cnt['positions']+=1
            returned=None
            for j,(p,h)in enumerate(c):
                W=o.add(W,gr.key(h,x))
                cnt['fees']+=1
                B=(o.named(p,d),J0)
                assert W<=B
                if W>=(o.named(p,d),):
                    assert j+1==len(c)or c[j+1][0]==p
                if W==B:
                    assert j+1==len(c)
                    U=gr._move(T[1:],lambda i:x+i-1 if i else p)
                    assert body<=U
                    b=0
                    if not v.plus and not v.rep:
                        while b<n and body>=U[:b+1]:b+=1
                        assert body[:b]==U[:b]
                    st[x][1]=(p,b)
                    cnt['full']+=1
                if st[p][1]:
                    r,l=st[p][1]
                    F=T[1]
                    k=next((i for i,(u,h)in enumerate(F)if not u),len(F))
                    sub=lambda i:r if not i else p if i==1 else x
                    a=remap(F[:k],sub)
                    cap=gr.strength(a,x)
                    assert W<=cap,(z,n,p,c,W,cap)
                    if W==cap:
                        cnt['touch']+=1
                        cnt['via']+=int(c[0][0]!=p)
                        actual=c[j+1:]
                        upper=remap(F[k:],sub)
                        assert actual<=upper and all(i==r for i,h in actual)
                        if actual==upper:
                            if v.plus:
                                assert m<st[r][0]
                                cnt['drop']+=1
                            elif v.rep:assert not body
                            else:returned=(r,l)
                if h[1]:walk(h[1],st)
            if returned:
                assert st[x][1] and st[x][1]<returned
                cnt['alias']+=1
            assert W<(o.named(x,d),)
    walk(f,())


def independent(z,n,f,cnt):
    d=z.D-1
    T=gr.step(z.form(),n)[1:]
    maximum=z.m-int(not z.next_leaf)
    def walk(t,prior):
        v=list(prior)
        first=len(v)
        for i,c in enumerate(t):
            x=len(v)
            end=next((k for k in range(i+1,len(t)) if not t[k] or t[k][0][0]<x),len(t))
            b=t[i+1:end]
            assert b<=gr._move(T,lambda p:p+x)
            count=0
            while count<len(b) and b[count]==receipt(z.D,x+count+1,x):
                count+=1
            assert count<=maximum
            if count and count<len(b):
                assert b[count][0][0]==x
            k=0
            if count==z.m:
                e=z.next_leaf-3
                if count<len(b):
                    for p,h in b[count]:
                        if p!=x or h!=(e,()):break
                        k+=1
            else:
                if count<len(b) and b[count][0]==receipt(z.D,x+1+count,x)[0]:
                    for p,h in b[count][1:]:
                        if p!=x or h!=(d,()):break
                        k+=1
            if count==maximum:assert k<=n+1
            v.append((count,k))
            W=()
            for p,h in c:
                W=o.add(W,gr.key(h,x))
                m,l=v[p]
                if p>=first and 0<x-p<=m:
                    assert not b and c==receipt(z.D,x,p)
                    cnt['private']+=1
                elif m<z.m:
                    assert W<(o.named(p,d),)+word((d,)*(l+1)),(z,n,p,m,l,W,c)
                    cnt['limit']+=1
                else:
                    assert W<word((z.next_leaf-3,)*(l+1)) or (h==gr.BARE and len(c)<=2 and first>p)
                    cnt['leaf']+=1
                if h[1]:walk(h[1],v)
    walk(f,())


def run(maxD=4,R=2,L=32,seed=563):
    cnt=Counter();rng=Random(seed)
    def examples():
        for u in values(maxD):yield u,inspect
        for a in range(3,maxD+3):
            for m in range(1,5):
                for y in (0,*range(3,a+1)):yield RepeatBlocks(a,m,y),independent
    for z,fn in examples():
        y=z.y();b=z.bt()
        cls=type(z)
        assert w.standard(y) and bt_standard(b)
        assert cls.read(False,y)==cls.read(True,b)==z
        cnt['terms']+=1
        for n in range(1,5):
            b0=bt_step(b,n)
            assert gr.decode(gr.step(z.form(),n))==b0
            for _ in range(R):
                q=b0
                for j in range(L):
                    if not q:break
                    f=gr.encode(q,check=False)
                    try:fn(z,n,f,cnt)
                    except:
                        print('failure',z,n,gr.format_compact(f)[:547],flush=True);raise
                    cnt['tables']+=1
                    q=bt_step(q,rng.choice((0,0,1,1,2,2,3)))
                    l=len(tuple(_word(q)))
                    if l>420 or l>18 and rng.randrange(12)==0:q=_prefix(q,rng.randint(12,min(300,l)))
    print(cnt,flush=True)

if __name__=='__main__':
    import sys
    run(*map(int,sys.argv[1:]))

