"""任意有限多普通行的动态、静态转移。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from full import template_self as s, double_code as dc
from full import template_weak as tw, template_y_weak as yy
from full import weak_y as wy, template_y_weak_epsilon as ep, template_charge as ch
from low.native_bt import _copy
from . import open_front as op, self_front as sf
from .elevated import bare,L,B,reindex
from .move_caps import inflate,deflate


P=wy.extend((),2,0)
Y1=op.FY+(17,)
B1=op.FB+(((3,(bare(4),)),),)


def border(bt):return B1 if bt else Y1
def sat(n):return 2*n+1
def dual(n):return 2*n+2


@dataclass(frozen=True)
class Packet:
    kids: tuple=()
    v: tuple=()


@dataclass(frozen=True)
class Tip:
    k:int
    core:tuple


@dataclass(frozen=True)
class Tree:
    tip:Tip
    low:Packet=Packet()


EMPTY=Packet()


def _stop(y,i,m):
    while i<len(y)and y[i]>m:i+=1
    return i




def _name(a,q,i):
    t=a[q]
    levels=[P]
    if q==2:
        if i!=0:raise ValueError("启用位置2的额外行")
        return P
    seen=[]
    # 已有单对全由上一次完整覆盖的最高点继承。
    h=wy.peak(t)
    while h>P:
        k=wy.root(h)
        seen.append(h)
        h=wy.peak(a[k])
    levels.extend(reversed(seen))
    levels.append(wy.extend((),q,0))
    return levels[i]


def _high(a,q,h):
    i=0
    out=[]
    while True:
        v=_name(a,q,i)
        out.append(v)
        if v==h:return out
        if v>h:break
        i+=1
    raise ValueError(("要求不是普通高行",q,h))


def ypacket(y,a,i,end,m,S):
    out=[]
    while i<end:
        if y[i]==m+1:
            v=sf.gy.unweak((m,)+y[i:end])[1]
            return Packet(tuple(out),v)
        j=_stop(y,i+1,y[i])
        out.append(ychild(y,a,i,j,S))
        i=j
    return Packet(tuple(out))


def ychild(y,a,i,end,S):
    c=a[i]
    # S 以位置 p=2 起首，随后是各活跃的饱和位置。
    j=max(k for k,x in enumerate(S)if c[x]>=B)
    t=S[:j+1]
    if c[2]==P:
        levels=[]
        step=2
        while True:
            marks=[k for k,x in enumerate(t) if c[x]>=P and len(_high(a,x,c[x]))>step-2]
            if not marks:break
            levels.append(max(marks))
            step+=1
        r=tuple(levels)
        own=sat(j)
        w=ypacket(y,a,i+1,end,y[i],t+(i,))
        split=next((k for k,x in enumerate(w.kids)if x.tip.k<=own),len(w.kids))
        return Tree(Tip(own,(r,w.kids[:split])),Packet(w.kids[split:],w.v))
    if c[2]!=B:raise ValueError(("低孩子首列异常",y,i,c))
    return ydual(y,a,i,end,t)


def ydual(y,a,i,end,t):
    k=2*(len(t)-1)
    q=t[-1]
    j=i+1
    raw=[(),(L,),(L,B)]
    # 新字母的前缀是 1,2,4。0 与次行名字保留。
    old={0:0,1:1,i:2}
    real=[i]
    marks=[]
    while j<end:
        z=a[j]
        u=next(r for r in reversed(real)if z[r])
        if u==i and z[i]==L:break
        if z[q]==B:
            f=(L,B)+tuple(reindex(z[v],old)for v in real)
            old[j]=len(raw)
            raw.append(f)
            real.append(j)
            j+=1
        else:
            if z[q]!=L:raise ValueError(("保留区有其它强度",y,j))
            e=min(end,_stop(y,j,y[u]))
            if e<=j:raise ArithmeticError("低片为空")
            w=ypacket(y,a,j,e,y[u],t[:-1])
            marks.append((len(raw),old[u],w))
            j=e
    d=wy.decode(tuple(raw))
    g=list(d)
    for b,v,w in reversed(marks):g.insert(b,yy.Weak(d[v],w))
    w=ypacket(y,a,j,end,y[i],t)
    return Tree(Tip(k,tuple(g)),w)


def yread(h):
    y=(1,2)+h
    a=wy.encode(y,check=False)
    p=ypacket(y,a,2+len(op.EY),len(y),4,(2,))
    if p.v or any(t.tip.k!=1 for t in p.kids):raise ValueError("须为外层三裸列")
    return p.kids


def stop_b(t,i,m):
    while i<len(t)and t[i][0][0]>=m:i+=1
    return i


def bpacket(t,base,i,end,u,S):
    a=[]
    while i<end:
        c=t[i]
        if c==bare(u):
            v=tuple(()if z==c else _copy((z,),0,-base-i)[0]for z in t[i:end])
            return Packet(tuple(a),v)
        j=min(end,stop_b(t,i+1,base+i))
        a.append(bchild(t,base,i,j,S))
        i=j
    return Packet(tuple(a))


def bchild(t,base,i,end,S):
    c=t[i]
    if len(c)<2 or any(h for _,h in c):
        raise ValueError(("新首列应为双裸或三裸",base,i,c,S))
    j=S.index(c[1][0])
    path=S[:j+1]
    if len(c)>=3:
        r=tuple(path.index(u)for u,v in c[2:])
        own=sat(j)
        w=bpacket(t,base,i+1,end,base+i,path+(base+i,))
        split=next((k for k,x in enumerate(w.kids)if x.tip.k<=own),len(w.kids))
        return Tree(Tip(own,(r,w.kids[:split])),Packet(w.kids[split:],w.v))
    return bdual(t,base,i,end,path)


def bdual(t,base,i,end,path):
    r=base+i
    q=path[-1]
    j=i+1
    while j<end:
        c=t[j]
        if c[0]==(r,())and(len(c)==1 or (not c[1][1]and c[1][0]<=q)):break
        j+=1
    def internal(f,b,idx):
        out=[]
        a=0
        n=len(idx)
        while a<len(f):
            c=f[a]
            u=c[0][0]
            if c==bare(u)or (len(c)>1 and c[1][0]<q):
                e=stop_b(f,a+1,u)
                w=bpacket(f,b,a,e,u,path[:-1])
                out.append(tw.Weak(idx[u],w))
                a=e
            else:
                ids=idx|{b+a:n}
                out.append(tuple((idx[p],internal(h,b+a+1,ids))for p,h in c))
                idx=ids
                n+=1
                a+=1
        return tuple(out)
    core=((),sf.tg.HEAD)+internal(t[i+1:j],r+1,{q:0,r:1})
    return Tree(Tip(2*(len(path)-1),core),bpacket(t,base,j,end,r,path))


def bread(h):
    t=((),)+_copy(h[1:],1,-1)
    p=bpacket(t,0,2,len(t),0,(0,))
    if p.v or any(z.tip.k!=1 for z in p.kids):raise ValueError("须为外层三裸列")
    return p.kids


def unpack(bt,h):return (bread if bt else yread)(h)


def _yprefix(a,u):
    return tuple(L if t else () for t in a[u])+(L,)+((),)*(len(a)-u-1)


def put_ykids(a,u,S,w):
    for t in w.kids:put_y(a,u,S,t)
    if w.v:
        first=len(a)
        left=_yprefix(a,u)
        for c in wy.encode(sf.gy.thin_power(w.v),check=False)[1:]:
            a.append(left+tuple(wy.moved(h,1,first-1)for h in c[1:]))


def put_y(a,u,S,g):
    z=len(a)
    n=g.tip.k//2
    path=S[:n+1]
    if len(path)!=n+1:raise ValueError("次行祖先不足")
    c=list(_yprefix(a,u))
    c[1]=B
    for r in path:c[r]=B
    if g.tip.k%2:
        r,high=g.tip.core
        for depth,index in enumerate(r):
            q=path[index]
            h=_name(a,q,depth)
            c[q]=h
            for j,v in enumerate(a[q]):
                if v>=h:c[j]=h
        a.append(tuple(c))
        for m in high:put_y(a,z,path+(z,),m)
    else:
        a.append(tuple(c))
        short=g.tip.core
        letters=tuple(t for t in short if type(t)is int)
        cols=wy.encode(letters,check=False)
        names={0:0,1:1,2:z}
        actors={4:z}
        k=3
        for d in short[3:]:
            if isinstance(d,yy.Weak):
                put_ykids(a,actors[d.owner],path[:-1],d.name)
            else:
                col=list(a[z]) + [()]*(len(a)-z)
                for j,t in enumerate(cols[k][2:],2):
                    col[names[j]]=reindex(t,names)
                actors[d]=len(a)
                names[k]=len(a)
                a.append(tuple(col))
                k+=1
    put_ykids(a,z,path,g.low)


def ywrite(gs):
    a=list(wy.encode((1,2)+op.EY,check=False))
    for g in gs:put_y(a,2,(2,),g)
    return wy.decode(tuple(a))[2:]


def put_bkids(out,base,u,S,w):
    for g in w.kids:put_b(out,base,u,S,g)
    if w.v:
        k=base+len(out)
        out.extend(bare(u)if not c else _copy((c,),0,k)[0]for c in w.v)


def put_b(out,base,u,S,g):
    z=base+len(out)
    n=g.tip.k//2
    t=S[:n+1]
    if len(t)!=n+1:raise ValueError("次行祖先不足")
    if g.tip.k%2:
        r,high=g.tip.core
        out.append(bare(u,t[-1],*(t[j]for j in r)))
        for m in high:put_b(out,base,z,t+(z,),m)
    else:
        out.append(bare(u,t[-1]))
        def inner(f,org,stack):
            a=[]
            for c in f:
                if isinstance(c,tw.Weak):put_bkids(a,org,stack[c.parent],t[:-1],c.name)
                else:
                    stack+=(org+len(a),)
                    a.append(tuple((stack[p],inner(h,org+len(a)+1,stack))for p,h in c))
            return tuple(a)
        out.extend(inner(g.tip.core[2:],z+1,(t[-1],z)))
    put_bkids(out,base,z,t,g.low)


def bwrite(gs):
    r=list(((),)+_copy(op.EB[1:],1,-1))
    for g in gs:put_b(r,0,0,(0,),g)
    return (sf.tg.HEAD,)+_copy(tuple(r[1:]),0,1)


def build(bt,gs):return (bwrite if bt else ywrite)(gs)


def _cmp(a,b):return (a>b)-(a<b)


def _lex(a,b,compare):
    for x,y in zip(a,b):
        d=compare(x,y)
        if d:return d
    return _cmp(len(a),len(b))


def packets(bt,p,q):
    return _lex(p.kids,q.kids,lambda x,y:trees(bt,x,y)) or _cmp(p.v,q.v)


def trees(bt,x,y):
    return tips(bt,x.tip,y.tip)or packets(bt,x.low,y.low)


def ops(bt):return tw if bt else yy


def _ordered(values,fun):
    from functools import cmp_to_key
    return tuple(sorted(set(values),key=cmp_to_key(fun)))


@lru_cache(maxsize=16384)
def tips(bt,x,y):
    if x==y:return 0
    if x.k!=y.k:return _cmp(x.k,y.k)
    if x.k%2:
        a,p=x.core
        b,q=y.core
        return _cmp(a,b)or _lex(p,q,lambda r,t:trees(bt,r,t))
    op1=ops(bt)
    zones=_ordered(tuple(op1.names(x.core))+tuple(op1.names(y.core)),lambda p,q:packets(bt,p,q))
    tags={w:(((),)if bt else(1,))*(j+1)for j,w in enumerate(zones)}
    def build(h):return op1.build(op1.relabel(h,tags))
    return _cmp(build(x.core),build(y.core))


def heads(w):
    for g in w.kids:
        yield g.tip
        yield from heads(g.low)


def pack(bt,tip,m):
    op1=ops(bt)
    atoms=_ordered((k for w in op1.names(tip.core)for k in heads(w)),lambda x,y:tips(bt,x,y))
    labels={u:m+i for i,u in enumerate(atoms)}
    side=s.side(bt)
    def val(v):
        u=ep.cnf(v,side)
        return ep.rename_cnf(u,{x:s.index(bt,x)for x in set(ep.leaves(u))})
    def child(t):return ch.step(labels[t.tip],tuple(map(child,t.low.kids)),val(t.low.v))
    def weight(w):
        z=ch.number(tuple(map(child,w.kids))+ch.parts(val(w.v)))
        return ep.restore_cnf(z,side,{i:s.epsilon(bt,i)for i in set(ep.leaves(z))})
    tab={w:weight(w)for w in set(op1.names(tip.core))}
    t=op1.build(op1.relabel(tip.core,tab))
    return t[(1 if bt else 2):],atoms


def unroll(bt,d,k,atoms,m):
    side=s.side(bt)
    op1=ops(bt)
    h=s.raw(bt,d)
    def highest(z):return max(ep.leaves(z),default=-1)
    def packet(x):
        z=ch.parts(x)
        i=0
        out=[]
        while i<len(z) and highest(z[i])>=m:
            v=highest(z[i])
            a=ch.parts(z[i])
            if a[0]==ep.Atom(v):a=a[1:]
            out.append(Tree(atoms[v-m],packet(ch.number(a))))
            i+=1
        b=ch.number(z[i:])
        return Packet(tuple(out),ep.restore_cnf(b,side,{j:s.epsilon(bt,j)for j in set(ep.leaves(b))}))
    def read(w):
        y=ep.cnf(w,side)
        return packet(ep.rename_cnf(y,{x:s.index(bt,x)for x in set(ep.leaves(y))}))
    return Tip(k,op1.relabel(h,{v:read(v)for v in set(op1.names(h))}))


class Front(s.Translator):
    def __init__(self,bt,*,check=True):
        super().__init__(bt,self.resolve,check=check)

    def tree(self,g,m):
        new=Packet(tuple(self.tree(q,m)for q in g.low.kids),s.map_cnf(g.low.v,self.bt,self.move_small))
        return Tree(self.tip(g.tip,m),new)

    @lru_cache(maxsize=32768)
    def tip(self,t,m):
        bt=self.bt
        if t.k%2:
            r,hi=t.core
            return Tip(t.k,(r,tuple(self.tree(q,m)for q in hi)))
        d,a=pack(bt,t,m)
        if self.check:
            dc.least(bt,d)
            if dc.tree(bt,d).head!=d:raise ValueError("压缩后不是实头")
            if unroll(bt,d,t.k,a,m)!=t:raise ValueError("压缩前后不一致")
        b=tuple(self.tip(q,m)for q in a)
        z=self.head(d)
        r=unroll(not bt,z,t.k,b,m)
        if self.check and pack(not bt,r,m)!=(z,b):raise ValueError("压缩复算不一致")
        return r

    def resolve(self,bt,h):
        if h==border(bt):return border(not bt)
        if h<op.border(bt):return op.translate(h,bt)
        if h>border(bt):raise s.Missing(bt,h)
        m=max((s.index(bt,v)+1 for v in s.leaves(bt,h)),default=0)
        pure=h
        if bt:
            a=((),)+_copy(h[1:],1,-1)
            expected=inflate(a)
            if self.check and deflate(expected)!=a:raise ValueError(("升降帽失败",a,expected))
            pure=(sf.tg.HEAD,)+_copy(expected[1:],0,1)
        g=unpack(bt,pure)
        if self.check and build(bt,g)!=pure:raise ValueError(('次行表未能还原',h,g))
        z=tuple(self.tree(t,m)for t in g)
        r=build(not bt,z)
        if self.check and unpack(not bt,r)!=z:raise ValueError(('输出次行表未能还原',r,z))
        if not bt:
            a=((),)+_copy(r[1:],1,-1)
            expected=deflate(a)
            if self.check and inflate(expected)!=a:raise ValueError(("降升帽失败",a,expected))
            r=(sf.tg.HEAD,)+_copy(expected[1:],0,1)
        return r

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
