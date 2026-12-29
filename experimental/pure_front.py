"""无标记的全部行数。以普通弱区为独立名字。见 pure_front.md。"""
from __future__ import annotations
from functools import lru_cache
from low import plain_y, static_norm
from full import strong as st
from full import double_code as dc, template_pair_rows as rows
from full import template_y_weak as yy, template_weak as tw
from full import template_y_weak_epsilon as ep, template_self as s
from full import template_graft as tg, graft_y as gy

B1=(tg.HEAD,((1,(((2,()),),)),))
Y1=(4,9)


def border(bt):return B1 if bt else Y1
def star_border(bt):return tg.star(rows.B_THETA,B1)if bt else gy.star(rows.Y_THETA,Y1)
def weak(bt):return tw if bt else yy
def unit(bt,k):return ((),)*k if bt else (1,)*k


def read(bt,d):
    return tw.code(((),)+d)if bt else yy.code((1,2)+d,check=False)


def write(bt,g,values):
    return weak(bt).build(g,values)[1 if bt else 2:]


def bare_table(y):
    """y=(1,2,4,...)。去掉首根的纯行表。"""
    g=plain_y.encode(y)
    if g[:3]!=(((),False),((0,),False),((1,1),False))or any(t for p,t in g):
        raise ValueError("须在无标记的强词初段内")
    return ((),)+tuple(tuple((v-1,())for v in p)for p,t in g[2:])


@lru_cache(maxsize=16384)
def small(bt,d):
    """只处理正整数弱名。"""
    if d>=border(bt):raise ValueError("超出纯行字母段")
    if bt:
        y=(4,)
        while small(False,y)<d:
            last=y[-1]
            parent=next(i for i in reversed((1,2)+y[:-1])if i<last)
            lo=4
            hi=1+(last if last==parent+1 else last*2)
            while lo+1<hi:
                q=(lo+hi)//2
                z=y+(q,)
                if st.standard((1,2)+z)and small(False,z)<=d:lo=q
                else:hi=q
            if lo==4:raise ValueError("给定 BT 字母不在有限普通弱名域中")
            y+=(lo,)
        if small(False,y)!=d:raise ValueError("无法反读双裸字母")
        return y
    y=(1,2)+d
    b=static_norm.normalize(bare_table(y))
    w=dc.encode(True,b,check=False)
    if len(w)!=1:raise ArithmeticError("应当只含一个双裸字母")
    return w[0]


def _run(d,bt,change,theta,check):
    if theta:
        p=rows.B_THETA if bt else rows.Y_THETA
        if not p<=d<star_border(bt):raise ValueError("超出 D 后纯行字母段")
    elif not d or d>=border(bt):raise ValueError("超出纯行字母段")
    if check:dc.least(bt,d)
    g=read(bt,d)
    names=sorted(set(weak(bt).names(g)))
    t=write(bt,g,{x:unit(bt,j+1)for j,x in enumerate(names)})
    if theta:
        p=rows.B_THETA if bt else rows.Y_THETA
        q=rows.Y_THETA if bt else rows.B_THETA
        shape=dc.tree(bt,t)
        if shape.head!=p:raise ValueError("需要 D 起始的低孩子字母")
        z=q
        for e in shape.children:
            f=small(bt,dc.pack(bt,e))
            z=(gy.star if bt else tg.star)(z,f)
        if shape.exponent:
            z=(gy.weak if bt else tg.weak)(z,unit(not bt,len(shape.exponent)))
    else:z=small(bt,t)
    t=read(not bt,z)
    new={unit(not bt,j+1):change(v)for j,v in enumerate(names)}
    if check:
        if set(new)!=set(weak(not bt).names(t)):raise ArithmeticError("普通弱名集合改变")
        if any(a>=b for a,b in zip(tuple(new.values()),tuple(new.values())[1:])):
            raise ValueError("给定对应不严格保序")
    result=write(not bt,t,new)
    if check:dc.least(not bt,result)
    return result


def shift(d,bt,change,*,theta=False,check=True):
    """change 在普通弱名上调用。"""
    return _run(d,bt,change,theta,check)


def via_leaves(d,bt,change,theta,check):
    if change is None:
        def change(x):return s.epsilon(not bt,s.index(bt,x))
    return _run(d,bt,lambda x:s.map_cnf(x,bt,change),theta,check)


def translate(d,bt=False,change=None,*,check=True):
    """change 在普通 ε 叶上调用。"""
    return via_leaves(d,bt,change,False,check)


def right(d,bt=False,change=None,*,check=True):
    return via_leaves(d,bt,change,True,check)
