"""在有活跃三行的公用表上作局部加帽。"""
from low.native_bt import _copy


def _run(c,x,s):return len(c)>=s and all(z==(x,()) for z in c[:s])
def _sat(c,old):
    return len(c)>=3 and not any(h for p,h in c[:3]) and old[c[2][0]]


def _last(t,x,s):
    p,h=t[-1][-1]
    if h:return t[:-1]+(t[-1][:-1]+((p,_last(h,x,s)),),)
    if p!=x+1 or len(t[-1])>s:return t
    return t[:-1]+(t[-1][:-1]+((x,()),),)


def _hat(b,x,s):
    return (((x,()),)*s,)+_last(_copy(b,x,1),x,s)


def _first(t,x):
    out=[]
    for c in t:
        a=[]
        for p,h in c:
            if p==x:
                a.append((x,()))
                return tuple(out)+(tuple(a),),True
            v,stop=_first(h,x)
            a.append((p-int(p>x),v))
            if stop:return tuple(out)+(tuple(a),),True
        out.append(tuple(a))
    return tuple(out),False


def _end(t,i,x):
    while i<len(t)and t[i][0][0]>=x:i+=1
    return i


def _high(t,i,x,s):
    while i<len(t)and (t[i][0][0]>x or _run(t[i],x,s+1)):i+=1
    return i


def up(t,i,x):
    s=len(t[i])+1
    j=_high(t,i+1,x,s)
    if j<=i+1:return t
    hat=_hat(t[i+1:j],x,s)
    k=_end(t,j+1,x+1)if j<len(t)else j
    if j<len(t) and t[j][0][0]==x and hat<_copy(t[j:k],x+j-i,i+1-j):hat=()
    return t[:i+1]+hat+_copy(t[j:],x+j-i,i+1+len(hat)-j)


def down(t,i,x):
    s=len(t[i])+1
    if i+1==len(t)or t[i+1]!=((x,()),)*s:return t
    j=_high(t,i+2,x+1,s)
    if j==i+2:return t
    b,_=_first(t[i+2:j],x)
    k=_end(t,j,x+1)
    hat=_hat(b,x,s)
    cut=k if hat==t[i+1:k]else i+1
    return t[:i+1]+b+_copy(t[cut:],x+cut-i,i+1+len(b)-cut)


def wave(t,stack,H,step):
    out=[]
    k=len(stack)
    for c in t:
        a=_sat(c,stack)
        stack+=(a,)
        if a:out.append(c)
        else:out.append(tuple((p,wave(h,stack,H,step))for p,h in c))
    z=tuple(out)
    for i in range(len(z)-1,-1,-1):
        if stack[k+i]and len(z[i])==H:z=step(z,i,k+i)
    return z


def height(t,stack=(True,)):
    n=3
    for c in t:
        a=_sat(c,stack)
        stack+=(a,)
        if a:n=max(n,len(c))
        else:
            for p,h in c:
                if h:n=max(n,height(h,stack))
    return n


def waved(t,step):
    k=height(t[1:])
    levels=range(3,k)
    if step is down:levels=reversed(levels)
    for h in levels:t=((),)+wave(t[1:],(True,),h,step)
    return t


def inflate(t):
    return waved(t,up)


def deflate(t):
    return waved(t,down)
