"""正首对角的弱参数和单次跨父。见 direct_power.md。"""
from __future__ import annotations
from dataclasses import dataclass
from full import weak_y as wy,ordinal_y as oy
from full.normal_y import normalize
from full.embedding import bt_standard
from full.blocks import split_bt
from low.native_bt import _copy,bt_step,show_bt
from .direct_words import cn,terminal


def _check(w):
    cn._valid(w)
    if not w or not w[0]:raise ValueError("这里要求非空且首次数为正")


def seed(w):
    w=tuple(w);_check(w)
    return oy.thin(cn.y_diagonal(w))


def ypower(w,u,*,normal=False):
    y=seed(w)
    if not oy.is_thin(u):raise ValueError("需提供薄参数词")
    v=y[:-1]+tuple(a+y[-1]-1 for a in u)
    return normalize(v)if normal else v


def insert(p,w,roots,at):
    """从位置 at 开始给 p 写整批根列。roots 为 BT 指数的非增表。"""
    out=[]
    for r in roots:
        x=at+len(out)
        out.append(terminal(w,p,x))
        out.extend(c or ((x,()),) for c in _copy(r,0,x+1))
    return tuple(out)


def bpower(w,roots,*,check=True):
    w=tuple(w);_check(w)
    roots=tuple(tuple(r)for r in roots)
    if any(a<b for a,b in zip(roots,roots[1:])):raise ValueError("参数必须非增")
    b=((),)+insert(0,w,roots,1)
    if check and not bt_standard(b):raise ValueError("所得普通表不标准")
    return b


def powers_from_bt(b,*,check=True):
    b=tuple(b)
    if len(b)<2 or check and not bt_standard(b):raise ValueError("需要非平凡标准项")
    w=tuple(len(h)for _,h in b[1])
    _check(w)
    roots=[]
    i=1
    while i<len(b):
        if b[i]!=terminal(w,0,i):raise ValueError("不在同一纯对角幂组")
        e=next((j for j in range(i+1,len(b)) if not b[j]or b[j][0][0]==0),len(b))
        part=tuple(() if c==((i,()),)else c for c in b[i+1:e])
        roots.append(_copy(part,0,-i-1))
        i=e
    if bpower(w,roots,check=False)!=b:raise ArithmeticError("同一轮读写不符")
    if check and not all(bt_standard(r)for r in roots):raise ValueError("有非标准参数")
    return w,tuple(roots)


def pair_given_exponents(b,convert,*,normal=True):
    """convert 为调用者提供的严格较小 BT 参数转 Y。"""
    w,v=powers_from_bt(b)
    t=()
    for u in v:
        a=oy.thin(convert(u))if u else ()
        t+=(1,)+tuple(j+1 for j in a)
    return ypower(w,t,normal=normal)


def cross(w,*,normal=True):
    a=seed(w)
    y=a+(a[-1]+2,)
    b=bpower(w,((),),check=False)+(((1,()),(0,())),)
    if normal:
        h=cn.y_diagonal(w)
        y=h+(h[-1]+1,)+y[1:]
    return y,b


def which(t,bt=False):
    """识别标准的单次跨父点，返回 W 或 None。"""
    t=tuple(t)
    if bt:
        if len(t)!=3 or t[-1]!=((1,()),(0,())):return None
        candidate=tuple(len(h)for r,h in t[1])
        if not candidate or not candidate[0]:return None
        try:y,b=cross(candidate,normal=False)
        except ValueError:return None
        return candidate if b==t else None
    if len(t)<3 or t[0]!=1:return None
    cols=wy.encode(t,check=False)
    candidate=()
    p=0
    while p+1<len(t):
        c=cols[p+1]
        if not c[p] or len(c[p])!=2 or wy.root(c[p])!=p or c[:p]!=cols[p]:break
        e=wy.degree(c[p])
        if not p and not e or p and candidate[-1]<e:break
        candidate+=(e,)
        p+=1
    for n in range(len(candidate),0,-1):
        w=candidate[:n]
        if cross(w)[0]==t:return w
    return None


def translate(t,bt=False):
    z=which(t,bt)
    if z is None:raise ValueError("本接口只处理正首对角以后的一次 [1,0]")
    return cross(z)[not bt]
