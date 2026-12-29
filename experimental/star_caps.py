"""一档 ω 的活动加帽。见 star_caps.md。"""
from __future__ import annotations
from low.native_bt import _copy
from .move_caps import _hat,_first,_end


def star(v,host):return (v,(((host,()),),))
def infinite(c):return c and bool(c[-1][1])
def tag(c,host):return c and c[-1]==star(c[-1][0],host)


def live(c,old):
    if not c:return False
    if tag(c,len(old)):return old[c[-1][0]]!=0
    return len(c)>=3 and not any(h for p,h in c[:3])and old[c[2][0]]!=0


def _inf(c,x):return c[0][0]==x and bool(c[0][1])
def _hi(c,x,s):return c[0][0]>x or _inf(c,x)or len(c)>s and c[s][0]==x
def _end_hi(t,j,x,s):
    while j<len(t)and _hi(t[j],x,s):j+=1
    return j


def _end_inf(t,j,x):
    while j<len(t)and (t[j][0][0]>x or _inf(t[j],x)):j+=1
    return j


def _clip(t,x,s):
    # 必须在 x 的初始 ω 子树中才取非零保护段。
    def go(f,base,types):
        out=[]
        for i,c in enumerate(f):
            if base==x+1 and c[0][0]==x and not c[0][1]:
                return tuple(out),True
            k=base+i
            a=[]
            for j,(q,w)in enumerate(c):
                if w and w!=(((k,()),),):
                    v,stop=go(w,k+1,types+[False])
                    a.append((q,v))
                    if stop:return tuple(out)+(tuple(a),),True
                else:a.append((q,w))
            z=False
            if tag(c,k):
                p=c[-1][0]
                z=p>=x and types[p-x]
            if len(c)>=s and not c[s-1][1] and c[s-1][0]>=x and types[c[s-1][0]-x]:
                assert not any(v for q,v in c[:s])
                return tuple(out)+(c[:s],),True
            types.append(z)
            out.append(tuple(a))
        return tuple(out),False
    return go(t,x+1,[True])[0]


def up(t,i,x):
    s=len(t[i])+1
    j=_end_hi(t,i+1,x,s)
    if j<=i+1:return t
    a=t[i+1:j]
    h=_clip(a,x,s)
    if h==a:return t
    k=_end(t,j+1,x+1)if j<len(t)else j
    z=_hat(a,x,s)
    if j<len(t)and t[j][0][0]==x and z<_copy(t[j:k],x+j-i,i+1-j):z=()
    b=h+_copy(z,x+1,len(h))
    return t[:i+1]+b+_copy(t[j:],x+j-i,i+1+len(b)-j)


def down(t,i,x):
    s=len(t[i])+1
    a=_end_inf(t,i+1,x)
    u=x+a-i
    if a==len(t)or t[a]!=((x,()),)*s:return t
    j=_end_hi(t,a+1,u,s)
    if j==a+1:return t
    p,_=_first(_copy(t[a+1:j],u,x+1-u),x)
    h=t[i+1:a]
    if p<=h:return t
    if _clip(p,x,s)!=h:raise ValueError(("保护前段不同",x,p,h,_clip(p,x,s)))
    k=_end(t,j,u)
    z=_hat(p,x,s)
    cut=k if z==_copy(t[a:k],u,x+1-u)else a
    return t[:i+1]+p+_copy(t[cut:],x+cut-i,i+1+len(p)-cut)


def _tail(t,i,x):
    j=i
    while j<len(t) and (t[j][0][0]>x or t[j][0][0]==x and (t[j][0][1]or len(t[j])>1 and t[j][1][0]==x)):j+=1
    return j


def wrap(t,i,x):
    j=_tail(t,i+1,x)
    if j==i+1:return t
    q=t[i][0][0]
    a=(((x,()),star(q,x+1)),)+_copy(t[i+1:j],x,1)
    k=_end(t,j+1,x+1)if j<len(t)else j
    if j<len(t) and t[j][0][0]==x and a<_copy(t[j:k],x+j-i,i+1-j):a=()
    return t[:i+1]+a+_copy(t[j:],x+j-i,i+1+len(a)-j)


def unwrap(t,i,x):
    if i+1==len(t):return t
    q=t[i][0][0]
    if t[i+1]!=((x,()),star(q,x+1)):return t
    j=_tail(t,i+2,x+1)
    if j==i+2:return t
    b=_copy(t[i+2:j],x+1,-1)
    k=_end(t,j,x+1)
    cut=k if k==j else i+1
    return t[:i+1]+b+_copy(t[cut:],x+cut-i,i+1+len(b)-cut)


def wave(t,stack,H,step):
    out=[]
    k=len(stack)
    for c in t:
        a=live(c,stack)
        kind=(-1 if len(c)==1 and stack[c[0][0]]>0 else -2)if a and c[-1][1] else len(c)if a else 0
        stack+=(kind,)
        if a:out.append(c)
        else:out.append(tuple((p,wave(h,stack,H,step))for p,h in c))
    z=tuple(out)
    for i in range(len(z)-1,-1,-1):
        if stack[k+i]==H:z=step(z,i,k+i)
    return z


def height(t,stack=(3,)):
    n=3
    for c in t:
        a=live(c,stack)
        kind=(-1 if len(c)==1 and stack[c[0][0]]>0 else -2)if a and c[-1][1]else len(c)if a else 0
        stack+=(kind,)
        if a:n=max(n,len(c))
        else:
            for p,h in c:
                if h:n=max(n,height(h,stack))
    return n


def inflate(t):
    for h in range(3,height(t[1:])):
        t=((),)+wave(t[1:],(3,),h,up)
    return ((),)+wave(t[1:],(3,),-1,wrap)


def deflate(t):
    t=((),)+wave(t[1:],(3,),-1,unwrap)
    for h in reversed(range(3,height(t[1:]))):
        t=((),)+wave(t[1:],(3,),h,down)
    return t
