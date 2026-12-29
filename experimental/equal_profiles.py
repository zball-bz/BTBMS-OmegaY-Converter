"""同一个祖先下反复出现第三位，检查首件界、剩余次数和重置。"""
from __future__ import annotations
from collections import Counter
from functools import lru_cache
from random import Random
from full.third_repeat import Equal,gr,B,w,G
from experimental.fork_neighbor_checks import val
from experimental.fork_rows_cover import word,o
from experimental.sibling_checks import rel,body
from low.native_bt import bt_step,_word,_prefix

def types(d):
    for b in range(d+5,Equal(d+3,d+4).top):
        z=Equal(d+3,b)
        if z.family in ('rep','self','alias','raise'):yield z

def place(row,s,t,g,p):
    return gr._move((row,),lambda j:xlate(j,s,t,g,p))[0]

def xlate(j,s,t,g,p):
    if j>=s:return j-s+t
    if j:return g
    return p

def full(z,x,p):
    return place(z.form()[1],1,x,None,p)

def mark(z,x,g,p):
    return place(z.row(2),2,x,g,p)

def reset(z,x,g,p):
    return mark(z,x,g,p)[:-1] + (((p,(z.d,())),)if z.h<z.d else ())+((p,B),)

def count(z):
    return z.m-1-int(z.name=='crest')

def branch(z,n):
    shift=z.family=='rep' and z.k==z.j and z.k>1
    return bt_step(z.bt(),n+int(shift))

def bound(z,p):
    return gr.strength(full(z,p+1,p),p+1)

def terminal(z,p,k):
    return val(z.d,z.j-1,p)+word((z.k-1,)*k)

def quote(z,p):
    if z.family=='alias':return val(z.d,z.h,p)
    if z.family=='raise':return bound(z,p)[:-1]
    raise ValueError

def score(z,tail,x,p):
    i=0
    while i<len(tail)and tail[i]==mark(z,x+i+1,x,p):
        i+=1
    k=0
    if z.family in ('rep','self'):
        if len(tail)>i:
            red=tail[i]
            expected=tuple(h for a,h in mark(z,x+i+1,x,p)[:-1])
            before=tuple((x,h)for h in expected)
            if red[:len(before)]==before:
                for a,h in red[len(before):]:
                    if a!=x or h!=(z.k-1,()):break
                    k+=1
        return i,k
    if z.family=='alias':
        l=0
        y=x
        while l+i<len(tail):
            if any(tail[l+j]!=mark(z,y+j+1,y,p)for j in range(i)):break
            if tail[l+i]!=reset(z,y+i+1,y,p):break
            l+=i+1
            y=x+l
            k+=1
    return i,k

def groups(z,T,x):
    k=0
    l=0
    b=count(z)
    while l+b+1<len(T):
        p=x+l
        if T[l]!=full(z,p+1,p):break
        if any(T[l+j+1]!=mark(z,p+j+2,p+1,p)for j in range(b)):break
        if T[l+b+1]!=mark(z,p+b+2,p+1,p)[:-1]:break
        k+=1
        l+=b+2
    return k

def inspect(z,n,f,st):
    kind=z.family
    d=z.d
    c=count(z)
    T=gr.encode(branch(z,n),check=False)
    def layer(F,old):
        stack=list(old)
        base=len(old)
        for i,col in enumerate(F):
            st['points']+=1
            x=base+i
            t=body(F,i,base)
            assert t<=gr._move(T[1:],lambda j:j+x)
            rank=groups(z,t,x) if kind=='raise'else 0
            assert rank<=n
            stack.append((None,t,rank))
            total=()
            for l,(a,h)in enumerate(col):
                total=o.add(total,gr.key(h,x))
                root,T_a,r=stack[a]
                D=bound(z,a)
                st['charges']+=1
                assert total<=D,(x,a,total,D,col)
                if total==D:
                    assert l+1==len(col)
                    q,b=score(z,t,x,a)
                    st['full']+=1
                    assert q<=c,(q,c,x,a,t)
                    if q==c and kind!='raise':
                        assert b<=n+1,(z,n,b,x,t)
                    if q==c and kind=='alias':assert b<=n
                    stack[x]=((a,q,b),t,rank)
                if root is not None:
                    p,q,b=root
                    if a>=base and x<=a+q:
                        assert not t and col==mark(z,x,a,p),(x,a,p,q,t,col)
                        st['mark']+=1
                    elif kind in ('rep','self'):
                        assert total<terminal(z,p,b+1),(z,x,a,q,b,total,terminal(z,p,b+1),T_a)
                        st['quota']+=1
                    else:
                        E=quote(z,p)
                        assert total<=E,(z,n,x,p,a,q,b,col,total,E,T_a)
                        if total==E:
                            st['exact']+=1
                            if kind=='raise':
                                assert not col[l+1:]
                                assert rel(t,x)<rel(stack[p][1],p)
                                if q==c:
                                    assert rank<stack[p][2]
                                    st['drop']+=1
                                elif rank>=stack[p][2]:
                                    st['short_equal']+=1
                                entry=a+q+1
                                assert T_a[q]==mark(z,entry,a,p)[:-1]
                                u=body(T_a,q,a+1)
                                assert rel(t,x,(p,a))<=rel(u,entry,(p,a))
                                st['envelope']+=1
                            else:
                                R=reset(z,x,a,p)
                                tail=tuple(s for s in R if s[0]==p)
                                assert col[l+1:]<=tail and all(a0==p for a0,h0 in col[l+1:])
                                if col[l+1:]==tail:
                                    assert score(z,t,x,p)<(q,b),(z,x,a,q,b,t,score(z,t,x,p))
                                    st['alias_drop']+=1
                                    if q<c:st['short_drop']+=1
                if h[1]:layer(h[1],stack)
    layer(f,[])

def test(d=1,count=40,L=28,seed=961):
    rng=Random(seed)
    st=Counter()
    pool=list(types(d))
    for _ in range(count):
        term=rng.choice(pool)
        z=Equal(term.a,term.b,rng.randint(2,5))
        st[z.family]+=1
        for n in range(1,4):
            b=branch(z,n)
            path=[n]
            for i in range(L):
                if not b:break
                f=gr.encode(b,check=False)
                try:inspect(z,n,f,st)
                except:
                    print('bad',z,z.spec,path,gr.format_compact(f)[:582],flush=True);raise
                st['tables']+=1
                k=rng.choice((0,0,1,1,2,3));path.append(k)
                b=bt_step(b,k)
                size=len(tuple(_word(b)))
                if size>540 or size>28 and rng.random()<.11:
                    b=_prefix(b,rng.randint(16,min(size,224)))
    print(st)
if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))

