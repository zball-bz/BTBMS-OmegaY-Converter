"""任意多档对角前缀的双向增删。输入与输出为全双裸码中的一个字母。

四个变换本身不调用定价器。跨侧交换仍为猜想，见 diagonal_lift.md。
"""
from __future__ import annotations
from functools import lru_cache

from full import double_code as dc, weak_y as wy, strong
from .graded_trees import _need, Outside
from .three_digits import _l

P=(1,2,4)
B=((1,()),)*3
BOTTOM_Y=(4,8)
BOTTOM_B=(dc.HEAD,B)
L0=wy.extend((),0,0)
L1=wy.extend((),1,0)

def _level(k):
    _need(type(k)is int and k>0,"对角次数必须是正整数")

def _limit(bt,k):
    if not bt:return (4,k+9)
    return (dc.HEAD,((1,_l(2,k)+(((2,()),),)),))

def _inside(bt,h,d):
    floor=BOTTOM_B if bt else BOTTOM_Y
    _need(floor<=h<_limit(bt,d),"余项在可插入区间外")

def _high(t):
    return next((i for i in range(1,len(t)) if t[i]<=7),len(t))


def _profile(a):
    return wy.packed(a,False)[1]


@lru_cache(maxsize=16384)
def put_y(h,d,*,check=True):
    """在字母开头的两条普通行与第三条行之间插入一档，必要时修正末笔。"""
    _level(d)
    _inside(False,h,d)
    if check:dc.least(False,h)
    j=_high(h)
    t=strong.BASE+h[:j]
    A,P0=wy.packed(t,False)
    last=A[-1]
    fix=wy.bad_root(last)==2 and last[2]==L1
    if fix:A=A[:-1]+(wy._read(P0,t[-1]-1),)
    pre=P+(d+8,)
    G=list(wy.encode(pre,check=False))
    for c in A[3:]:
        G.append(wy._copy(P0,G,c,2,1))
    v=wy.decode(tuple(G))[2:]
    if fix:v=v[:-1]+(v[-1]+1,)
    v+=h[j:]
    if check:dc.least(False,v)
    return v


def _pull(h):
    if not h:return ()
    _need(all(i!=2 for i,d in wy.pairs(h)),"间隙内出现了独立的实地址")
    return wy.moved(h,3,-1)


@lru_cache(maxsize=16384)
def remove_y(z,*,check=True):
    """从层上读下标，删去一列并恢复一侧的终结差。"""
    _need(len(z)>=3 and z[0]==4 and z[1]>=9,"没有首个正档")
    if check:dc.least(False,z)
    d=z[1]-8
    j=_high(z)
    _need(j>=3,"未进入新档的正文")
    A=wy.encode(strong.BASE+z[:j],check=False)
    out=list(A[:3])
    for k,c in enumerate(A[4:],4):
        h=tuple(_pull(x)for x in c[3:])
        if k==len(A)-1 and c[2]==L1 and h[0]==L0:
            h=(L1,)+h[1:]
        out.append(c[:2]+h)
    f=wy.decode(tuple(out))[2:]+z[j:]
    _inside(False,f,d)
    _need(put_y(f,d,check=check)==z,"不在对角插入的像内")
    return d,f



def _third(c):
    for i,(p,h) in enumerate(c):
        if i==2 or h:return i
    return None


def _transform(b,d,remove):
    """只在第三单位的付款链通到块首时改列。同样追入所有附高。"""
    def visit(f,live):
        out=[]
        for c in f:
            x=len(live)
            i=_third(c)
            take=i is not None and live[c[i][0]]
            live=live+(take,)
            if take and remove:
                p,h=c[i]
                _need(h==_l(x,d) and len(c)>i+1 and c[i+1][0]==p,
                    "同一档的第三行没有完整副本")
                run=() if c[i+1][1] else ((p,()),)*(2-i)
                c=c[:i]+run+c[i+1:]
            u=tuple((a,visit(h,live) if h else ())for a,h in c)
            if take and not remove:
                p=c[i][0];j=i
                while j and c[j-1][0]==p:j-=1
                _need(u[i][1]<=_l(x,d),"原收费越过了插入的档")
                u=u[:j]+((p,_l(x,d)),)+u[i:]
            out.append(u)
        return tuple(out)
    return (dc.HEAD,)+visit(b[1:],(False,True))


@lru_cache(maxsize=16384)
def put_bt(b,d,*,check=True):
    _level(d)
    _inside(True,b,d)
    if check:dc.least(True,b)
    z=_transform(b,d,False)
    if check:dc.least(True,z)
    return z


@lru_cache(maxsize=16384)
def remove_bt(z,*,check=True):
    _need(len(z)>=2 and z[0]==dc.HEAD and len(z[1])>1,"没有可抽出的纯双宿主")
    if check:dc.least(True,z)
    d=len(z[1][0][1])
    _level(d)
    b=_transform(z,d,True)
    _inside(True,b,d)
    _need(put_bt(b,d,check=check)==z,"删档后没有回到原表")
    return d,b

def raise_block(bt,levels,h,*,check=True):
    """levels 按不增顺序。由低到高反向插入。"""
    levels=tuple(levels)
    _need(not any(a<b for a,b in zip(levels,levels[1:])),"次数须弱降")
    for n in reversed(levels):
        h=(put_bt if bt else put_y)(h,n,check=check)
    return h


def lower_block(bt,t,*,check=True):
    """返回能连续取出的最长档串和余项。无可抽出的档时第一项为空。"""
    if check:dc.least(bt,t)
    levels=[]
    while True:
        try:d,u=(remove_bt if bt else remove_y)(t,check=check)
        except (ValueError,ArithmeticError):return tuple(levels),t
        if levels and levels[-1]<d:return tuple(levels),t
        levels.append(d)
        t=u
