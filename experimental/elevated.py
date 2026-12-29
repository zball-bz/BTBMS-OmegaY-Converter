"""三裸根内的任意双裸字母。见 elevated.md。"""
from __future__ import annotations
from functools import lru_cache
from dataclasses import dataclass
from full import template_self as s, double_code as dc, template_y_weak_epsilon as ep
from full import template_y_weak as yy, template_weak as tw, weak_y as wy
from full import template_charge as ch
from . import open_front as op, self_front as sf
from low.native_bt import _copy


bare=sf.bare
G0=bare(0,0,0)
Y1=op.FY+(14,)
B1=op.FB+(bare(3,3,1),)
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
        if p<1 or p>=len(stack)or stack[p]is None:raise ValueError("越过一片或使用旧根")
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
    g=((),)+extract_b(a[1:],(None,0),1)
    if isinstance(g[-1],tw.Weak)and g[-1].parent==0:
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
    u=g.head[1:]+((tw.Weak(0,g.zone),)if g.zone!=Zone() else ())
    return (G0,)+install_b(u,(1,),2)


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
    if d[0]!=8:raise ValueError("须从 8 起首")
    a=wy.encode((1,2,4)+d,check=False)
    short=[(),(L,)]
    old={0:0,1:1}
    retained=[3]
    stk=[0]
    marks=[]
    i=1
    while i<len(d):
        while d[stk[-1]]>=d[i]:stk.pop()
        m=d[stk[-1]]
        if d[i]-m in (1,3,4):
            j,w=yzone(d,i,m)
            marks.append((len(short),retained.index(stk[-1]+3)+1,w))
            i=j
        else:
            c=a[i+3]
            if c[1:3]!=(B,B):raise ValueError(('须有两笔次行',d,i,c))
            v=(L,)+tuple(reindex(c[k],old)for k in retained)
            old[i+3]=len(short)
            short.append(v)
            retained.append(i+3)
            stk.append(i)
            i+=1
    lab=tuple(wy.decode(tuple(short)))
    g=list(lab)
    for j,u,w in reversed(marks):g.insert(j,yy.Weak(lab[u],w))
    if isinstance(g[-1],yy.Weak)and g[-1].owner==2:
        return Group(tuple(g[:-1]),g[-1].name)
    return Group(tuple(g))


@lru_cache(maxsize=16384)
def give_y(g):
    head=g.head
    c=tuple(t for t in head if type(t)is int)
    a=wy.encode(c,check=False)
    real=wy.encode((1,2,4,8),check=False)
    z=real+tuple((L,B,B)+tuple(wy.moved(v,2,2)for v in w[1:])for w in a[2:])
    lab=wy.decode(z)[2:]
    y=[]
    last={}
    i=0
    seq=head+((yy.Weak(2,g.zone),)if g.zone!=Zone()else ())
    for item in seq:
        if isinstance(item,yy.Weak):
            m=last[item.owner]
            w=item.name
            for child in w.groups:y.extend(t+m-4 for t in give_y(child))
            for e in w.kids:y.extend(t+m-4 for t in sf.py.rise(e))
            if w.ordinary:y.extend(sf.gy.weak((m,),w.ordinary)[1:])
        else:
            last[item]=lab[i]
            if i:y.append(lab[i])
            i+=1
    return tuple(y)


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
    blocks=sf.ts.blocks(t)if bt else s.st.pieces(t)
    return blocks,e,g


def lower(bt,blocks,e,g,m):
    ops=tw if bt else yy
    if bt:
        t=((),)
        for b in blocks:t=sf.ts.place(t,b)
        skeleton=tw.code(t)
    else:
        t=(1,2)+tuple(x for b in blocks for x in b)
        skeleton=yy.code(t,check=False)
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


class Front(s.Translator):
    def __init__(self,bt,*,check=True):
        super().__init__(bt,self.resolve,check=check)

    @lru_cache(maxsize=32768)
    def core(self,h,m):
        bt=self.bt
        w,a,b=lift(bt,h,m)
        if self.check:
            for d in w:dc.least(bt,d)
            if any(d<e for d,e in zip(w,w[1:])):raise ValueError("双裸列失序")
            assert lower(bt,w,a,b,m)==h
        a1=tuple(map(self.head,a))
        b1=tuple(self.core(t,m)for t in b)
        y=s.map_word(w,bt,self.head,self.move_small)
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
