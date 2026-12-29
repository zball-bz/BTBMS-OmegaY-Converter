"""在任一正首直接树的末个根孩子上使用普通幂与转向最早父。"""
from __future__ import annotations
from dataclasses import dataclass
from low.native_bt import _copy,bt_step,show_bt
from full import weak_y as wy,ordinal_y as oy,strong
from full.normal_y import normalize
from full.embedding import bt_standard
from .direct_words import Direct,read,emit,width
from .strong_crown import crown


@dataclass(frozen=True)
class Switch:
    tree:Direct

    def __post_init__(self):
        r=self.tree.rows
        if not r or not r[-1][0][0]:raise ValueError("末个根记录必须有正首次数")

    @property
    def strict(self):
        a=self.tree.rows
        return len(a)==1 or a[-2]>a[-1]

    @property
    def x(self):return 1+width(self.tree.rows[:-1])

    @property
    def s(self):return oy.thin(self.tree.y())

    @property
    def q(self):
        d=[()]
        u,v=self.tree.rows[-1]
        emit(d,0,u,v)
        return len(self.s)-len(d)

    def bt(self):
        if not self.strict:raise ValueError("末个根块与前一块相等")
        return self.tree.bt()+(((self.x,()),(0,())),)

    def y(self,*,raw=False):
        if not self.strict:raise ValueError("末个根块与前一块相等")
        s=self.s
        z=s+(s[self.q]+2,)
        return z if raw else explicit(self)

    def bp(self,exps,*,check=True):
        if any(a<b for a,b in zip(exps,exps[1:])):raise ValueError("参数应依次不增")
        H=self.tree.bt()
        x=self.x
        b=H[:x]
        for v in exps:
            p=len(b)
            b+=_copy(H[x:],x,p-x)
            b+=tuple(c or ((p,()),)for c in _copy(v,0,len(b)))
        if check and not bt_standard(b):raise ValueError("参数幂超过标准范围")
        return b

    def yp(self,u,*,raw=True):
        if not oy.is_thin(u):raise ValueError("参数必须为薄词")
        q,s=self.q,self.s
        z=list(s[:q])
        for v in u:
            if v==1:z.extend(s[q:])
            else:z.append(v+s[q]-1)
        t=tuple(z)
        return t if raw else normalize(t)


def relative(x):
    """去掉薄直接头的最低行，恢复标准直接记录表。"""
    c=wy.encode(x,check=False)
    if c[1]!=(wy.extend((),0,0),):return None
    a=[()]
    for r in c[2:]:
        if r[0]!=wy.extend((),0,0):return None
        if any(h and h[0][1]==0 for h in r[1:]):return None
        a.append(tuple(wy.moved(h,1,-1)for h in r[1:]))
    return read(wy.decode(tuple(a)))


def alternative(v):
    """若 H 全部在 W 之上且 W 被 H 的某末词真延长，合并一次重复。"""
    H=v.tree.rows[:-1]
    if H and v.tree.rows[-1][1]==H and H[-1][0][:len(v.tree.rows[-1][0])]==v.tree.rows[-1][0]:
        return Direct(H)
    return v.tree


def folded(v):
    h=alternative(v)
    y=h.y()
    s=oy.thin(y)
    q=len(s)-(len(v.s)-v.q)
    z=s+(s[q]+2,)
    return z


def explicit(v):
    h=alternative(v)
    y=h.y()
    z=folded(v)
    q=len(y)-(len(v.s)-v.q)
    return y+(y[q]+1,)+z[1:]


def which(t,bt=False):
    t=tuple(t)
    if bt:
        if len(t)<3 or not t[-1]or t[-1][1:]!=((0,()),):return None
        x=read(t[:-1],True)
        if x is None:return None
        try:v=Switch(x)
        except ValueError:return None
        return v if v.strict and v.bt()==t else None
    if not t or 2 not in t:return None
    i=t.index(2)
    r=(1,)+t[i:]
    if len(r)<4:return None
    try:
        x=relative(r[:-1])
        if x is None or not x.rows:return None
        v=Switch(x)
        if v.strict and explicit(v)==t:return v
        W=x.rows[-1][0]
        for k in range(1,len(W)):
            v=Switch(Direct(x.rows+((W[:k],x.rows),)))
            if explicit(v)==t:return v
    except (ValueError,IndexError):pass
    return None


def translate(t,bt=False):
    s=which(t,bt)
    if s is None:raise ValueError("不在正首直接树转向根的范围")
    return explicit(s)if bt else s.bt()
