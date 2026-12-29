"""外层真正早根先计价，再读取饱和表。"""
from __future__ import annotations
from functools import lru_cache
from dataclasses import dataclass
from full import template_self as s, double_code as dc, template_y_weak_epsilon as ep
from full import template_y_weak as yy, template_weak as tw, weak_y as wy
from full import template_charge as ch
from . import open_front as op, self_front as sf, priced
from low.native_bt import _copy


bare=sf.bare
G0=bare(0,0,0)
Y1=op.FY+(17,26,31)
B1=op.FB+(((3,(bare(4,3),)),),)
L=wy.extend((),0,0)
B=wy.extend((),1,0)


def border(bt):return B1 if bt else Y1


@dataclass(frozen=True)
class Zone:
    groups: tuple=()
    kids: tuple=()
    ordinary: tuple=()


@dataclass(frozen=True)
class Group:
    head: tuple
    zone: Zone=Zone()


def bzone(f,i,x,base):
    j=i
    while j<len(f) and f[j][0][0]>=x:j+=1
    low=bare(x)
    a=[]
    b=[]
    while i<j and f[i]in(bare(x,0),bare(x,0,0)):
        k=i+1
        while k<j and f[k][0][0]>x:k+=1
        r=base+i
        v=(((0,()),)*len(f[i]),)+sf.ts.move(f[i+1:k],r,1)
        if len(f[i])==3:
            if b:raise ValueError("三裸晚于双裸")
            a.append(take_b(v))
        else:b.append(v)
        i=k
    if i<j and f[i]!=low:raise ValueError("低段后出现强列")
    old=tuple(() if c==low else _copy((c,),0,-base-i)[0]for c in f[i:j])
    return j,Zone(tuple(a),tuple(b),old)


def extract_b(f,stack,n):
    i=0
    out=[]
    def lookup(p):
        if p<0 or p>=len(stack)or stack[p]is None:raise ValueError("越过一片或使用旧根")
        return stack[p]
    while i<len(f):
        c=f[i]
        x=c[0][0]
        if c in (bare(x),bare(x,0),bare(x,0,0)):
            j,w=bzone(f,i,x,len(stack)-i)
            out.append(tw.Weak(lookup(x),w))
            stack+=(None,)*(j-i)
            i=j
        else:
            out.append(tuple((lookup(q),extract_b(h,stack+(n,),n+1)) for q,h in c))
            stack+=(n,)
            n+=1
            i+=1
    return tuple(out)


@lru_cache(maxsize=16384)
def take_b(a):
    if a[0]!=G0:raise ValueError("须从三裸起首")
    g=((),G0)+extract_b(a[1:],(0,1),2)
    if isinstance(g[-1],tw.Weak)and g[-1].parent==1:
        return Group(g[:-1],g[-1].name)
    return Group(g)


def install_b(g,stack,n):
    out=[]
    for a in g:
        if isinstance(a,tw.Weak):
            x=stack[a.parent]
            w=a.name
            for e in tuple(map(give_b,w.groups))+w.kids:
                out.append(bare(x)+e[0][1:])
                out.extend(sf.ts.move(e[1:],1,n))
                n+=len(e)
            out.extend(bare(x)if not c else _copy((c,),0,n)[0]for c in w.ordinary)
            n+=len(w.ordinary)
        else:
            out.append(tuple((stack[p],install_b(h,stack+(n,),n+1))for p,h in a))
            stack+=(n,)
            n+=1
    return tuple(out)


@lru_cache(maxsize=16384)
def give_b(g):
    u=g.head[2:]+((tw.Weak(1,g.zone),)if g.zone!=Zone() else ())
    return (G0,)+install_b(u,(0,1),2)


def _stop(d,i,v):
    j=i
    while j<len(d) and d[j]>v:j+=1
    return j


def yzone(d,i,m):
    gs=[]
    es=[]
    while i<len(d)and d[i]==m+4:
        j=_stop(d,i+1,m+4)
        gs.append(take_y(tuple(x-m+4 for x in d[i:j])))
        i=j
    while i<len(d)and d[i]==m+3:
        j=_stop(d,i+1,m+3)
        es.append(sf.py.lower(tuple(x-m+4 for x in d[i:j])))
        i=j
    j=_stop(d,i,m)
    v=sf.gy.unweak((m,)+d[i:j])[1]if j>i else ()
    return j,Zone(tuple(gs),tuple(es),v)


def reindex(h,t):
    return tuple((0,t[p],n)for p,n in wy.pairs(h))+(wy.END,)if h else ()


@lru_cache(maxsize=16384)
def take_y(d):
    if d[0]!=8:raise ValueError("须为 8 组")
    head=[1,2,4,8]
    stack=[8]
    i=1
    while i<len(d):
        while stack[-1]>=d[i]:stack.pop()
        m=stack[-1]
        if d[i]-m in (1,3,4):
            j,w=yzone(d,i,m)
            if m==8:
                if j!=len(d):raise ValueError("组末附着未到末尾")
                return Group(tuple(head),w)
            head.append(yy.Weak(m,w))
            i=j
        else:
            stack.append(d[i])
            head.append(d[i])
            i+=1
    return Group(tuple(head))


@lru_cache(maxsize=16384)
def give_y(g):
    out=[]
    seq=g.head[3:]+((yy.Weak(8,g.zone),)if g.zone!=Zone()else ())
    for v in seq:
        if isinstance(v,yy.Weak):
            m,w=v.owner,v.name
            for child in w.groups:out.extend(t+m-4 for t in give_y(child))
            for e in w.kids:out.extend(t+m-4 for t in sf.py.rise(e))
            if w.ordinary:out.extend(sf.gy.weak((m,),w.ordinary)[1:])
        else:out.append(v)
    return tuple(out)


def show(bt,g):return (give_b if bt else give_y)(g)


def unpack(bt,h):
    if h[:len(op.e(bt))]!=op.e(bt):raise ValueError("需要指定早前缀")
    if bt:
        r=((),)+_copy(h[1:],1,-1)
        return tuple(take_b(g)for g in sf.ts.blocks(r)[1:])
    i=len(op.EY)
    out=[]
    while i<len(h):
        j=sf.py._stop(h,i+1,8)
        out.append(take_y(h[i:j]))
        i=j
    return tuple(out)


def build(bt,groups):
    if not bt:return op.EY+tuple(y for g in groups for y in give_y(g))
    r=((),)+_copy(op.EB[1:],1,-1)
    for g in groups:r=sf.ts.place(r,give_b(g))
    return (sf.tg.HEAD,)+_copy(r[1:],0,1)


def support(bt,zones):
    letters=set()
    heads=set()
    def e(n):
        letters.add(n.head)
        for u in n.children:e(u)
    def one(w):
        for g in w.groups:
            heads.add(g.head)
            one(g.zone)
        for t in w.kids:e(dc.tree(bt,t))
    for w in zones:one(w)
    order=lambda h:show(bt,Group(h))
    return tuple(sorted(letters)),tuple(sorted(heads,key=order))


def lift(bt,h,m):
    op1=tw if bt else yy
    zones=set(op1.names(h))
    e,g=support(bt,zones)
    ids={v:m+j for j,v in enumerate(e+g)}
    def ordinary(v):
        q=ep.cnf(v,s.side(bt))
        return ep.rename_cnf(q,{w:s.index(bt,w)for w in set(ep.leaves(q))})
    def low(n):
        return ch.step(ids[n.head],tuple(map(low,n.children)),ordinary(n.exponent))
    def children(w):
        return tuple(ch.step(ids[t.head],children(t.zone),ordinary(t.zone.ordinary))for t in w.groups)+tuple(low(dc.tree(bt,f))for f in w.kids)
    def weight(w):
        v=ch.number(children(w)+ch.parts(ordinary(w.ordinary)))
        return ep.restore_cnf(v,s.side(bt),{i:s.epsilon(bt,i)for i in set(ep.leaves(v))})
    t=op1.build(op1.relabel(h,{w:weight(w)for w in zones}))
    return t,e,g


def lower(bt,t,e,g,m):
    ops=tw if bt else yy
    skeleton=tw.code(t)if bt else yy.code(t,check=False)
    def top(v):return max(ep.leaves(v),default=-1)
    def zone(v):
        z=ch.parts(v)
        i=0
        a=[]
        b=[]
        while i<len(z)and top(z[i])>=m:
            j=top(z[i])
            seq=ch.parts(z[i])
            if seq[0]==ep.Atom(j):seq=seq[1:]
            w=zone(ch.number(seq))
            if j<m+len(e):
                if w.groups:raise ValueError("双裸树出现三裸子组")
                n=dc.Node(e[j-m],tuple(dc.tree(bt,h)for h in w.kids),w.ordinary)
                b.append(dc.pack(bt,n))
            else:
                if b:raise ValueError("三裸组晚于双裸树")
                a.append(Group(g[j-m-len(e)],w))
            i+=1
        tail=ch.number(z[i:])
        old=ep.restore_cnf(tail,s.side(bt),{j:s.epsilon(bt,j)for j in set(ep.leaves(tail))})
        return Zone(tuple(a),tuple(b),old)
    def unpacked(w):
        v=ep.cnf(w,s.side(bt))
        return zone(ep.rename_cnf(v,{u:s.index(bt,u)for u in set(ep.leaves(v))}))
    return ops.relabel(skeleton,{w:unpacked(w)for w in set(ops.names(skeleton))})


def embed(bt,g):
    if bt:return op.EB+_copy(_copy(g[1:],1,1),0,1)
    return op.EY+g[3:]


def strip(bt,h):
    if bt:return ((),)+_copy(_copy(h[len(op.EB):],1,-1),2,-1)
    return (1,2,4)+h[len(op.EY):]


class Front(s.Translator):
    def __init__(self,bt,*,check=True):
        super().__init__(bt,self.resolve,check=check)
        self.low=priced.Front(bt,check=check)
        self.low.head=self.head

    @lru_cache(maxsize=32768)
    def core(self,h,m):
        bt=self.bt
        w,a,b=lift(bt,h,m)
        if self.check:assert lower(bt,w,a,b,m)==h
        a1=tuple(map(self.head,a))
        b1=tuple(self.core(t,m)for t in b)
        d=embed(bt,w)
        t=self.low.resolve(bt,d)
        y=strip(not bt,t)
        if self.check and embed(not bt,y)!=t:raise ValueError("单根压价后未能反读")
        r=lower(not bt,y,a1,b1,m)
        if self.check and lift(not bt,r,m)!=(y,a1,b1):raise ValueError("反读未保持分组")
        return r

    def resolve(self,bt,h):
        if h==border(bt):return border(not bt)
        if h<op.border(bt):return op.translate(h,bt)
        if h>border(bt):raise s.Missing(bt,h)
        m=max((s.index(bt,v)+1 for v in s.leaves(bt,h)),default=0)
        def group(g):
            w=g.zone
            t=Zone(tuple(map(group,w.groups)),s.map_word(w.kids,bt,self.head,self.move_small),
                   s.map_cnf(w.ordinary,bt,self.move_small))
            return Group(self.core(g.head,m),t)
        groups=unpack(bt,h)
        if self.check and build(bt,groups)!=h:raise ValueError(('组形反读失败',h,groups))
        return build(not bt,tuple(map(group,groups)))

    @lru_cache(maxsize=32768)
    def head(self,h):
        if h<=op.border(self.bt):return op.translate(h,self.bt,check=self.check)
        if h>border(self.bt):raise s.Missing(self.bt,h)
        return super().head(h)
@lru_cache(maxsize=4)
def get(bt,check=True):return Front(bt,check=check)


def translate(z,bt=False,change=None,*,check=True):
    if z>border(bt):raise ValueError("超过指定字母段")
    if check:dc.least(bt,z)
    if z<=op.border(bt):return op.translate(z,bt,change,check=check)
    f=get(bt,check)
    if change is None:change=f.move_small
    out=s.map_word((z,),bt,lambda h:f.alphabet(h,change),change)[0]
    if check:dc.least(not bt,out)
    return out
