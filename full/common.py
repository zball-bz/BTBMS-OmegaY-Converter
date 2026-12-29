"""任意 J* 共同不动点的后继、区间表及 Θ 下标。见 common.md。"""
from __future__ import annotations
from functools import lru_cache
from low import bridge as low
from low import static_norm as st
from low.native_bt import _copy,bt_step
from . import static_bt as sb,static_y as sy,theta_bt as th,theta_y as ty
from . import blocks, strong, weak_y as wy
from . import ordinal_y as oy
from .normal_y import normalize
from .embedding import bt_standard,LIMIT
from .fan import Inconsistent
from .cross import _first

U=low.BT_OMEGA
Y_U=low.Y_OMEGA
ONE=((),)
def next_bt(b):
    return U if not b else sb.jump(b)


def next_theta_bt(b):
    b=b or U
    p=len(b)
    return sb.jump(b)+(((p,()),(0,())),)


@lru_cache(maxsize=65536)
def floor_bt(b):
    """输入为标准表。只比较完整外列前缀。空返回值表示没有正共同不动点。"""
    if b<U:return ()
    a=()
    cap=U
    for k in range(2,len(b)+1):
        q=b[:k]
        if q>=cap:
            a=q
            cap=sb.jump(a)
    return a


def is_fixed_bt(b):
    return bool(b and floor_bt(b)==b)


@lru_cache(maxsize=8192)
def floor_y_slow(y):
    """在弱 Y 下降树内逆查，作为前缀快捷方式的独立参考。"""
    if y<Y_U:return ()
    s=y
    while not sy.fixed(s):
        if s[-1]==1:s=s[:-1]
        else:
            i=_first(lambda j,s=s:sy.next_fixed(wy.step(s,j,check=False))>y)
            s=wy.step(s,i,check=False)
    return s


@lru_cache(maxsize=32768)
def floor_epsilon_y(y):
    while y:
        p=blocks.split_y(y,check=False)[0]
        v=oy.log_omega(oy.thin(p))
        if p==v:return v
        if v>p:raise Inconsistent("普通对数越界")
        y=v
    return ()


@lru_cache(maxsize=32768)
def floor_y(y):
    if y<Y_U:return ()
    t=strong.form(floor_epsilon_y(y),check=False)
    return normalize(strong.truncate(t,ty.GROUP))


def _closed(b):
    out=[]
    for x,c in enumerate(b):
        e=[]
        for p,h in c:
            inner=tuple(() if z==((x,()),)else z for z in h)
            body=_copy(inner,0,-x-1)
            if sb._mount(body,x,x+1)!=h:raise Inconsistent("闭高度移号不符")
            e.append((p,body))
        out.append(tuple(e))
    return tuple(out)


@lru_cache(maxsize=32768)
def raw_table(b):
    """同秩的有序静态表。每一个正指数仍按真 BT 语法表示。"""
    if b<U:return _closed(b)
    a=floor_bt(b)
    if a==b:return sb.tag(b)
    if not a<b<sb.jump(a):raise Inconsistent("未定位共同不动点区间")
    visible=sb.locate(a,b)
    return sb._wire(a,visible,lambda t,i:t,raw_table,a)


@lru_cache(maxsize=32768)
def table_bt(b):
    t=raw_table(b)
    if not st.ordered(t):raise Inconsistent("BT 的静态代表没有通过反列检查")
    q=st.normalize(t)
    if not is_fixed_bt(b) and any(v>=b for c in q for p,v in c):
        raise Inconsistent("普通项的静态支撑没有降低")
    return q

def theta_frame(b):
    """B 端的末组。返回 (先前的共同不动点, 挂入材料)，不存在则返回 None。"""
    if b==U or not b:return None
    p=max((j for j,c in enumerate(b) if j and c[0][0]==0),default=0)
    if p<2 or len(b)<p+2:return None
    a=b[:p]
    if not is_fixed_bt(a) or b[:p+2]!=sb.jump(a):return None
    try:v=th.unmount(p,b[p+2:])
    except (ValueError,ArithmeticError):return None
    if not v<b:raise Inconsistent("末组实参没有降低")
    return a,v


@lru_cache(maxsize=16384)
def index_bt(b):
    """从 1 起枚举正共同不动点，0 下标约定为 0。"""
    if not b:return ()
    if b==U:return ONE
    if not is_fixed_bt(b):raise ValueError("需要一枚正共同不动点")
    data=theta_frame(b)
    if data is None:return b
    a,t=data
    from experimental.fan_epsilon import exp_bt
    z=blocks.add_bt(index_bt(a),exp_bt(t,check=False),check=False)
    if z>=b:raise Inconsistent("Θ 末组没有严格较小的下标")
    return z


@lru_cache(maxsize=16384)
def index_y(y):
    if not y:return ()
    if not sy.fixed(y):raise ValueError("需要一枚正共同不动点")
    t=y
    while True:
        v=ty.theta(t)
        if v==y:return t
        if v<y:raise Inconsistent("Θ 逆查丢失目标")
        if t[-1]==1:t=t[:-1]
        else:
            j=_first(lambda i,t=t:ty.theta(wy.step(t,i,check=False))>=y)
            t=wy.step(t,j,check=False)


def _search_bt(compare):
    t=LIMIT
    while True:
        n=_first(lambda m,t=t:compare(bt_step(t,m))>=0)
        t=bt_step(t,n)
        if compare(t)==0:return t


@lru_cache(maxsize=4096)
def theta_bt(v):
    if not v:return ()
    def compare(t):
        p=floor_bt(t)
        z=index_bt(p)
        if z!=v:return (z>v)-(z<v)
        return int(t!=p)
    return _search_bt(compare)


def fixed2_bt(b):
    return is_fixed_bt(b) and index_bt(b)==b


def fixed2_y(y):
    return bool(y) and sy.fixed(y) and ty.theta(y)==y


def checked_bt(b):
    if not bt_standard(b):raise ValueError("要求小于上界的标准 BT 森林")
    return b


def map_table(g,translate):
    return tuple(tuple((p,translate(v))for p,v in c)for c in g)


def static_step(g,i):
    """静态表的指数按 Y 语法表示。只在当前表标准时使用。"""
    if not g or not g[-1]:return g[:-1]
    p,h=g[-1][-1]
    if not h:
        from .palette import step
        return step(g,i)
    if h[-1]==1:
        suffix=((p,h[:-1]),)*(i+int(len(g[-1])==1))
    else:
        suffix=((p,wy.step(h,i,check=False)),)
    return g[:-1]+(g[-1][:-1]+suffix,)


@lru_cache(maxsize=32768)
def table_y(y):
    if not y:return ()
    if y<Y_U:
        b=low.to_BT(y,check=False)
        return map_table(_closed(b),lambda v:low.from_BT(v,check=False))
    if sy.fixed(y):return sb.tag(y)
    parts=blocks.split_y(y,check=False)
    if len(parts)>1:
        g=[]
        for v in parts:
            k=len(g)
            g.extend(tuple((p+k,t)for p,t in c) for c in table_y(v))
        return tuple(g)
    z=sb.tag(y)
    while True:
        def read(i,z=z):
            t=static_step(z,i)
            return sy.materialize(t)
        n=_first(lambda i:read(i)>=y)
        z=static_step(z,n)
        if sy.materialize(z)==y:return z


@lru_cache(maxsize=8192)
def from_table_bt(g):
    """指定静态标准代表，幂指数已用 BT 给出。返回同秩的原生标准 BT。"""
    if not g:return ()
    v=g[1][0][1]if len(g)>1 and g[1]else ()
    a=floor_bt(v)
    if a and g==sb.tag(a):return a
    t=next_bt(a)
    while True:
        n=_first(lambda i,t=t:table_bt(bt_step(t,i))>=g)
        t=bt_step(t,n)
        if table_bt(t)==g:return t


def translate(bt,t,resolve=None,*,check=True):
    """只在正 Θ 不动点调用 resolve，返回 (结果,调用过的基点)。"""
    t=tuple(t)
    if check:
        if bt:checked_bt(t)
        elif not wy.standard(t):raise ValueError("需要标准 Y 词")
    pins={}
    @lru_cache(maxsize=None)
    def visit(u):
        if not u:return ()
        if (is_fixed_bt if bt else sy.fixed)(u):
            i=(index_bt if bt else index_y)(u)
            if i==u:
                if resolve is None:raise ValueError("需要额外标定正 Θ 不动点")
                z=resolve(u)
                if not (fixed2_y if bt else fixed2_bt)(z):raise Inconsistent("结果未落在对应不动点类")
                pins[u]=z
                return z
            if i>=u:raise Inconsistent("Θ 下标不降")
            return (ty.theta if bt else theta_bt)(visit(i))
        table=(table_bt if bt else table_y)(u)
        if any(v>=u for c in table for p,v in c):
            raise Inconsistent("静态表支撑不降")
        return (sy.materialize if bt else from_table_bt)(map_table(table,visit))
    out=visit(t)
    if check:
        if bt:
            if not wy.standard(out):raise Inconsistent("输出 Y 未过标准检查")
        else:checked_bt(out)
    return out,pins

