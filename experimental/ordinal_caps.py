"""静态幂行的多次分段加帽，限 ω⋅n+r。"""
from __future__ import annotations
from low.native_bt import _copy
from .move_caps import _first,_end
from .star_caps import star


ZERO=(0,0)
BASE=(0,3)
SINGLE=(0,1)


def weight(c):
    a=b=0
    for p,w in c:
        if w:a+=1;b=0
        else:b+=1
    return a,b


def next_grade(h):return h[0],h[1]+1
def limit_grade(h):return h[0]+1,0
def term(x,q,h):return (star(x,q),)*h[0]+((x,()),)*h[1]


def active(c,old):
    if not c:return False
    for i,(p,w)in enumerate(c):
        if w:
            return w==(((len(old),()),),)and old[p] is not None
        if i==2:return old[p]is not None
    return False


def _force(c,x):
    j=0
    while j<len(c)and c[j][0]==x:j+=1
    return weight(c[:j])


def _high(t,j,x,s):
    while j<len(t) and (t[j][0][0]>x or _force(t[j],x)>s):j+=1
    return j


def _last(t,x,s):
    p,h=t[-1][-1]
    if h:return t[:-1]+(t[-1][:-1]+((p,_last(h,x,s)),),)
    if p!=x+1 or weight(t[-1])>s:return t
    return t[:-1]+(t[-1][:-1]+((x,()),),)


def hat(t,x,s):
    return (term(x,x+1,s),)+_last(_copy(t,x,1),x,s)


def through(t,x,s):
    if not s[1]:return ()
    def clip(f,base,types):
        out=[]
        lim=limit_grade(s)
        for i,c in enumerate(f):
            if base==x+1 and c[0][0]==x and _force(c,x)<lim:
                return tuple(out),True
            n=ZERO
            full=False
            a=[]
            for p,w in c:
                n=limit_grade(n)if w else next_grade(n)
                if w and w!=(((base+i,()),),):
                    v,stop=clip(w,base+i+1,types+[False])
                    a.append((p,v))
                    if stop:return tuple(out)+(tuple(a),),True
                else:a.append((p,w))
                if p>=x and types[p-x]:
                    if n==s:return tuple(out)+(tuple(a),),True
                    if n>=lim:full=True
            out.append(tuple(a))
            types.append(full)
        return tuple(out),False
    return clip(t,x+1,[True])[0]


def up(t,i,x,s):
    j=_high(t,i+1,x,s)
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
    a=_high(t,i+1,x,s)if s[1]else i+1
    u=x+a-i
    if a==len(t)or t[a]!=term(x,u,s):return t
    j=_high(t,a+1,u,s)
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
    j=_high(t,i+1,x,SINGLE)
    if j==i+1:return t
    q=t[i][0][0]
    a=(((x,()),)+term(q,x+1,weight(t[i])),)+_copy(t[i+1:j],x,1)
    k=_end(t,j+1,x+1)if j<len(t)else j
    if j<len(t) and t[j][0][0]==x and a<_copy(t[j:k],x+j-i,i+1-j):a=()
    return t[:i+1]+a+_copy(t[j:],x+j-i,i+1+len(a)-j)


def unwrap(t,i,x):
    if i+1==len(t):return t
    q=t[i][0][0]
    if t[i+1]!=((x,()),)+term(q,x+1,weight(t[i])):return t
    j=_high(t,i+2,x+1,SINGLE)
    if j==i+2:return t
    b=_copy(t[i+2:j],x+1,-1)
    k=_end(t,j,x+1)
    cut=k if k==j else i+1
    return t[:i+1]+b+_copy(t[cut:],x+cut-i,i+1+len(b)-cut)


def _marked(c,stack,x):
    return c and c[0]==star(c[0][0],x) and all(z==c[0]for z in c) and stack[c[0][0]][0]+1==len(c)


def wave(t,stack,H,backward):
    out=[]
    k=len(stack)
    for c in t:
        a=active(c,stack)
        stack+=(weight(c)if a else None,)
        if a:out.append(c)
        else:out.append(tuple((p,wave(h,stack,H,backward))for p,h in c))
    z=tuple(out)
    for i in range(len(z)-1,-1,-1):
        q=stack[k+i]
        if q is None:continue
        if H is None:
            if _marked(z[i],stack,k+i):
                z=(unwrap if backward else wrap)(z,i,k+i)
        elif H==next_grade(q) or H==limit_grade(q):
            z=(down if backward else up)(z,i,k+i,H)
    return z


def height(t,stack=(BASE,)):
    y=0
    stops={}
    for c in t:
        if active(c,stack):
            p,b=weight(c)
            stops[0]=max(stops.get(0,0),len(c))
            stack+=((p,b),)
            y=max(y,p)
            h=ZERO
            for r,w in c:
                h=limit_grade(h)if w else next_grade(h)
                stops[h[0]]=max(stops.get(h[0],0),h[1])
        else:
            stack+=(None,)
            for r,w in c:
                if w:
                    j,k=height(w,stack)
                    y=max(y,j)
                    for p,b in k.items():stops[p]=max(stops.get(p,0),b)
    return y,stops


def cuts(t):
    y,k=height(t[1:])
    nmax=max((p+n for p,n in k.items()),default=3)
    return [(p,0)for p in range(1,y+1)]+[(p,n)for p in reversed(range(y+1))for n in range(1,nmax-p+2)]


def inflate(t):
    for h in cuts(t)+[None]:t=((),)+wave(t[1:],(BASE,),h,False)
    return t


def deflate(t):
    t=((),)+wave(t[1:],(BASE,),None,True)
    for h in reversed(cuts(t)):
        t=((),)+wave(t[1:],(BASE,),h,True)
    return t
