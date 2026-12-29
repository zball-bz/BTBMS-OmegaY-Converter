"""在实际使用的有限幂指数上作逐级加帽。"""
from __future__ import annotations
from functools import lru_cache
from low.native_bt import _copy
from .move_caps import _first,_end


ZERO=()
BASE=((),(),())
SINGLE=((),)


@lru_cache(maxsize=65536)
def price(h,x):
    if not h:return ()
    return tuple(() if c==((x,()),)else _copy((c,),0,-x-1)[0]for c in h)


@lru_cache(maxsize=65536)
def mount(a,x):
    return tuple(((x,()),)if not c else _copy((c,),0,x+1)[0]for c in a)


def raise_grade(c,u):
    j=len(c)
    while j and c[j-1]<u:j-=1
    return c[:j]+(u,)


def term(x,q,s):return tuple((x,mount(u,q))for u in s)


def weights(c,x):
    out=()
    for p,w in c:
        out=raise_grade(out,price(w,x))
        yield out


def grade(c,x):
    out=()
    for p,w in c:out=raise_grade(out,price(w,x))
    return out


def active(c,old):
    if not c:return False
    for i,(p,w)in enumerate(c):
        if w or i==2:return old[p]is not None
    return False


def _force(c,x,z):
    k=0
    while k<len(c)and c[k][0]==x:k+=1
    return grade(c[:k],z)


def _high(t,j,x,s,base):
    while j<len(t) and (t[j][0][0]>x or _force(t[j],x,j+base)>s):j+=1
    return j


def _last(t,x,s,base):
    p,h=t[-1][-1]
    q=base+len(t)-1
    if h:return t[:-1]+(t[-1][:-1]+((p,_last(h,x,s,q+1)),),)
    if p!=x+1 or grade(t[-1],q)>s:return t
    return t[:-1]+(t[-1][:-1]+((x,()),),)


def hat(t,x,s):
    return (term(x,x+1,s),)+_last(_copy(t,x,1),x,s,x+2)


def through(t,x,s):
    def clip(f,base,types):
        out=[]
        for i,c in enumerate(f):
            k=base+i
            if base==x+1 and c[0][0]==x:
                # 普通直接孩子在这一步应当收入帽内。
                if s in set(weights(c,k)):return tuple(out),True
            n=ZERO
            full=False
            a=[]
            for p,w in c:
                # 只有指向满足累计覆盖的旧正号时才关心幂值。
                relevant=p>=x and types[p-x]
                closed=not w or w[0]==((k,()),)
                if not closed:
                    v,stop=clip(w,k+1,types+[False])
                    a.append((p,v))
                    if stop:return tuple(out)+(tuple(a),),True
                else:a.append((p,w))
                if closed:n=raise_grade(n,price(w,k))
                if relevant:
                    if not closed:raise ValueError(('活动列有开高',x,c))
                    if n==s:return tuple(out)+(tuple(a),),True
                    if n>s:full=True
            out.append(tuple(a))
            types.append(full)
        return tuple(out),False
    return clip(t,x+1,[True])[0]


def up(t,i,x,s):
    base=x-i
    j=_high(t,i+1,x,s,base)
    if j==i+1:return t
    a=t[i+1:j]
    p=through(a,x,s)
    if p==a:return t
    k=_end(t,j+1,x+1)if j<len(t)else j
    z=hat(a,x,s)
    if j<len(t)and t[j][0][0]==x and z<_copy(t[j:k],x+j-i,i+1-j):z=()
    b=p+_copy(z,x+1,len(p))
    return t[:i+1]+b+_copy(t[j:],x+j-i,i+1+len(b)-j)


def down(t,i,x,s):
    a=_high(t,i+1,x,s,x-i)
    u=x+a-i
    if a==len(t)or t[a]!=term(x,u,s):return t
    j=_high(t,a+1,u,s,x-i)
    if j==a+1:return t
    p,_=_first(_copy(t[a+1:j],u,x+1-u),x)
    h=t[i+1:a]
    if p<=h:return t
    if through(p,x,s)!=h:raise ValueError(("保护前段不同",x,p,h,through(p,x,s)))
    k=_end(t,j,u)
    z=hat(p,x,s)
    cut=k if z==_copy(t[a:k],u,x+1-u)else a
    return t[:i+1]+p+_copy(t[cut:],x+cut-i,i+1+len(p)-cut)


def wrap(t,i,x):
    j=_high(t,i+1,x,SINGLE,x-i)
    if j==i+1:return t
    q=t[i][0][0]
    a=(((x,()),)+term(q,x+1,grade(t[i],x)),)+_copy(t[i+1:j],x,1)
    k=_end(t,j+1,x+1)if j<len(t)else j
    if j<len(t) and t[j][0][0]==x and a<_copy(t[j:k],x+j-i,i+1-j):a=()
    return t[:i+1]+a+_copy(t[j:],x+j-i,i+1+len(a)-j)


def unwrap(t,i,x):
    if i+1==len(t):return t
    q=t[i][0][0]
    if t[i+1]!=((x,()),)+term(q,x+1,grade(t[i],x)):return t
    j=_high(t,i+2,x+1,SINGLE,x-i)
    if j==i+2:return t
    b=_copy(t[i+2:j],x+1,-1)
    k=_end(t,j,x+1)
    cut=k if k==j else i+1
    return t[:i+1]+b+_copy(t[cut:],x+cut-i,i+1+len(b)-cut)


def _marked(c,stack,x):
    if not c or not c[-1][1]or c[0][0]!=c[-1][0]:return False
    q=c[0][0]
    a=grade(c,x)
    return raise_grade(stack[q],a[-1])==a


def wave(t,stack,H,backward):
    out=[]
    k=len(stack)
    for c in t:
        a=active(c,stack)
        stack+=(grade(c,len(stack))if a else None,)
        if a:out.append(c)
        else:out.append(tuple((p,wave(h,stack,H,backward))for p,h in c))
    z=tuple(out)
    for i in range(len(z)-1,-1,-1):
        q=stack[k+i]
        if q is None:continue
        if H is None:
            if _marked(z[i],stack,k+i):
                z=(unwrap if backward else wrap)(z,i,k+i)
        elif H==raise_grade(q,H[-1]):
            z=(down if backward else up)(z,i,k+i,H)
    return z


def available(t,stack=(BASE,)):
    for c in t:
        if active(c,stack):
            for a in weights(c,len(stack)):
                for i in range(1,len(a)+1):yield a[:i]
            stack+=(grade(c,len(stack)),)
        else:
            stack+=(None,)
            for r,w in c:
                if w:yield from available(w,stack)


def cuts(t):
    def key(s):
        q=s[-1]
        i=len(s)-1
        while i and s[i-1]==q:i-=1
        return q,s[:i],i-len(s)
    return sorted(set(available(t[1:])),key=key,reverse=True)


def inflate(t):
    for h in cuts(t)+[None]:t=((),)+wave(t[1:],(BASE,),h,False)
    return t


def deflate(t):
    t=((),)+wave(t[1:],(BASE,),None,True)
    for h in reversed(cuts(t)):
        t=((),)+wave(t[1:],(BASE,),h,True)
    return t
