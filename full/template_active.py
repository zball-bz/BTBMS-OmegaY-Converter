"""各个正档中同一批有序开口的两种读写，旧叶用有限名次。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from math import comb
from full import double_code as dc, template_y_weak_epsilon as ep
from full import template_promote_y as py, template_promote as pb
from full import template_omega as zz, graft_y as gy, weak_y as wy, embedding as emb
from low.native_bt import _copy


def seq(a):return (a,) if isinstance(a,ep.Atom) else a
def num(a):return a[0] if len(a)==1 and isinstance(a[0],ep.Atom) else tuple(a)
def side(bt):return "bt" if bt else "y"
def old(i):return ep.Atom((0,i))
def high(k):return ep.Atom((1,k))


def _insert(y,d,p):
    t=(1,d+2) if p==0 else (1,2,4,d+8)
    a=wy.encode(t,check=False)
    return wy.decode(a+tuple(a[-1]+tuple(wy.moved(q,0,p+1) for q in c)
                                for c in wy.encode(y)[1:]))


def _project(t,p):
    a=wy.encode(t,check=False)
    return wy.decode(((),)+tuple(tuple(wy.moved(k,p+1,-1-p) for k in c[p+1:])
                               for c in a[p+2:]))


def _embedded(bt,d,y):
    if d<2 or len(y)<2 or 1 in y[1:] or emb.dimension(y)>d-2:
        raise ValueError("额外入口须用较低次数的非平凡单根")
    if not bt:return _insert(y,d,2)[3:]
    s=emb.fixed(_insert(y,d-1,0),d-1)[1:]
    return (zz.column(((d,(),()),(0,(s,),()))),)


@dataclass(frozen=True,order=True)
class Key:
    """初段裸数在段 0。正档从入口字到纯次数字。"""
    level:int
    index:int=0
    source:tuple=()

    def head(self,bt):
        k=self.level
        i=self.index
        if k and i==2:return _embedded(bt,k,self.source)
        if self.source:raise ValueError("此入口不应有额外参数")
        if k==0:
            if type(i)is not int or i<2:raise ValueError("需给出至少两笔")
            if bt:return (zz.bare(i),)
            if i==2:return (7,)
            return tuple(2**j for j in range(3,i+1))
        if type(k)is not int or k<1 or i not in [0,1]:raise ValueError("无效的高叶")
        if bt:
            h=((((1,()),)*2,)*(k if i else k-1)) + (() if i else (((1,()),),))
            return (((0,h),),)
        x=k+8
        if not i:return (x,)
        r=comb(k+4,3)+3
        return x,x+r,x+2*r,x+2*r+k+5


@lru_cache(maxsize=32768)
def identify(bt,h):
    if bt:
        c=h[0]
        if not c[0][1]:k=Key(0,len(c))
        elif len(c)==1:
            z=c[0][1];k=Key(len(z),int(len(z[-1])==2))
        else:
            first,other=zz.open_column(c)
            d=first[0]
            g,=other[1]
            y=emb.inverse(((),)+g)
            if not y:raise ValueError("没有相应的额外入口")
            k=Key(d,2,_project(y,0))
    else:
        if h[0]==7:k=Key(0,2)
        elif h[0]==8:k=Key(0,len(h)+2)
        else:
            d=h[0]-8
            k=Key(d,int(len(h)>1))
            if k.head(False)!=h:k=Key(d,2,_project(py.P+h,2))
    if k.head(bt)!=h:raise ValueError("不在指定首段表中")
    return k


def _weak_y(owner,v):
    return tuple(q+owner-1 for q in gy.thin_power(v)[1:])


def put_y(h,children,v):
    return h+tuple(q+h[0]-4 for e in children for q in e)+_weak_y(h[0],v)


def get_y(e):
    h,v=gy.unweak(e)
    x=h[0]
    cap=2*x-4
    cuts=[]
    for j,t in enumerate(h[1:],1):
        if t<=cap:
            if t<x+3:raise ValueError("有可见的差二点")
            cuts.append(j);cap=t
    cuts.append(len(h))
    kids=tuple(tuple(q-x+4 for q in h[i:j])for i,j in zip(cuts,cuts[1:]))
    return h[:cuts[0]],kids,v


def _leaf(bt,e):
    if not bt:
        n=py.st.form(e,check=False)
        if any(t!=4 for t in n[2:]):raise ValueError("叶下标非有限")
        return len(n)-3
    if any(c!=dc.HEAD for c in e[1:]):raise ValueError("叶下标非有限")
    return len(e)-2


def _old(bt,v):
    a=ep.cnf(v,side(bt))
    return ep.rename_cnf(a,{e:(0,_leaf(bt,e)) for e in ep.leaves(a)})


def _restore(bt,v):
    t=side(bt)
    return ep.restore_cnf(v,t,{e:ep.epsilon(e[1],t) for e in ep.leaves(v)})


def leading(k,temp):
    tag=high(k)
    tail=seq(temp)
    if tail and ep.compare_cnf(tail[0],tag)>0:return num(tail)
    return num((tag,)+tail)


def encode_tree(bt,e):
    f,kids,v=(zz.peel_all if bt else get_y)(e)
    return leading(identify(bt,f),encode_forest(bt,kids,v))


def encode_forest(bt,kids,v):
    return num(tuple(encode_tree(bt,e) for e in kids)+seq(_old(bt,v)))


def decode_forest(bt,a):
    v=seq(a)
    children=[]
    j=0
    while j<len(v):
        k=max(ep.leaves(v[j]),default=(0,0))
        if not k[0]:break
        s=seq(v[j])
        if s[0]==ep.Atom(k):s=s[1:]
        u,t=decode_forest(bt,num(s))
        children.append((zz.join_all if bt else put_y)(k[1].head(bt),u,t))
        j+=1
    return tuple(children),_restore(bt,num(v[j:]))


def _finite(gamma):
    return all(x==() for x in seq(gamma))


def _screen(d,gamma):
    if type(d)is not int or d<1:raise ValueError("正档从 1 开始")
    if not gamma or not ep.valid_cnf(gamma):raise ValueError("须为正的正规价格")
    for tag,a in ep.leaves(gamma):
        if not tag:
            if type(a)is not int or a<0:raise ValueError("低叶下标错误")
        elif a>Key(d):raise ValueError("开价超过本档入口")


def install(bt,d,gamma):
    """构造实头。编号 d 与原生首次数相差一。"""
    _screen(d,gamma)
    if bt:
        es,v=decode_forest(True,gamma)
        return (dc.HEAD,)+_copy(zz.single(d-1,es,v)[1:],0,1)
    x=8+d
    rs=seq(gamma)
    if _finite(gamma):rs=rs[1:]
    kids=tuple(put_y((x,),*decode_forest(False,u))for u in rs)
    if ep.compare_cnf(gamma,high(Key(0,2)))>0:
        _,f,m,_=Key(d,1).head(False)
        return (4,x,f)+tuple(k+m-x for e in kids for k in e)
    return (4,)+put_y((x,),kids,())


def project(bt,h):
    """反查档和正规价格。两端都用原样回写检查像。"""
    if bt:
        f=((),)+_copy(h[1:],1,-1)
        if len(f)!=2 or len(f[1])!=1:raise ValueError("非单一槽")
        k,es,v=zz.split(f)
        d=k+1
        u=encode_forest(True,es,v)
    else:
        x=h[1]
        d=x-8
        _,z,m,_=Key(d,1).head(False)
        if len(h)>2 and h[2]==z:
            cuts=[i for i in range(3,len(h)) if h[i]==m]+[len(h)]
            es=tuple(tuple(k+x-m for k in h[i:j])for i,j in zip(cuts,cuts[1:]))
            f,v=(x,),()
        else:
            f,es,v=get_y(h[1:])
        if len(f)!=1 or v:raise ValueError("首段有实后体")
        vs=[]
        for e in es:
            g,kids,t=get_y(e)
            if g!=f:raise ValueError("不是同名首段")
            vs.append(encode_forest(False,kids,t))
        u=num(tuple(vs))
        if _finite(u):u=((),)+tuple(vs)
    if install(bt,d,u)!=h:raise ValueError("不在像内")
    return d,u


def convert(bt,h):return install(not bt,*project(bt,h))


def rightmost(u):
    while u and not isinstance(u,ep.Atom):u=u[-1]
    return u.name if isinstance(u,ep.Atom) else None

def is_anchor(bt,h,*,embedded=False):
    if len(h)<2:raise ValueError("实头太短")
    body=_copy(h[1:],1,-1) if bt else h[1:]
    k=identify(bt,body)
    if k.source and not embedded:raise ValueError("额外入口仅用于子序")
    return k


def anchor(bt,k):
    g=k.head(bt)
    return (dc.HEAD,)+_copy(g,0,1) if bt else (4,)+g


def atom(bt,h,*,embedded=False):
    """只配原样自返原子，作为 template_self.Translator 的回调。"""
    if __package__:
        from .template_self import Missing
    else:
        from template_self import Missing
    try:
        d,t=project(bt,h)
        if not embedded and any(a and k.source for a,k in ep.leaves(t)):
            raise Missing(bt,h)
        return install(not bt,d,t)
    except (ValueError,IndexError,AssertionError,StopIteration,TypeError):
        pass
    try:
        k=is_anchor(bt,h,embedded=embedded)
    except (ValueError,IndexError,AssertionError,StopIteration,TypeError):
        raise Missing(bt,h) from None
    return anchor(not bt,k)


def large_atom(bt,h):
    """含额外入口，只断言保持子序的先后和普通叶。"""
    return atom(bt,h,embedded=True)
