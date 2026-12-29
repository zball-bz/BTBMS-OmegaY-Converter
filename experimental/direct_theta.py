"""静态表、Θ 和直接树右路幂的联合邻界。"""
from __future__ import annotations
from functools import lru_cache
from low import static_norm as st, bridge as low
from full import blocks, common as cm, static_y as sy, theta_y as ty
from full import static_bt as sb, weak_y as wy, theta_bt as th
from full.embedding import bt_standard
from . import fan_epsilon as eps
from . import direct_bounds as db, direct_interior as di
from .direct_closure import Pair,ZERO,ONE,Between,hit,endpoint,price,lift
from .strong_crown import open_crown,crown

START=Pair(cm.Y_U,cm.U)


@lru_cache(maxsize=8192)
def first_index(bt,x):
    if not x:return ()
    if bt:return cm.index_bt(x)
    if x==cm.Y_U:return (1,)
    raw=open_crown(x)
    if raw[-len(ty.GROUP):]==ty.GROUP:
        base=crown(raw[:-len(ty.GROUP)])
        if base<x and cm.floor_y(base)==base:
            h=first_index(False,base)+(1,)
            if ty.theta(h)==x:return h
    return cm.index_y(x)


def base_floor(bt,x):
    return (cm.floor_bt if bt else cm.floor_y)(x)


@lru_cache(maxsize=8192)
def fixed_floor(bt,x):
    a=base_floor(bt,x)
    if not a:return ()
    v=first_index(bt,a)
    if v==a:return a
    return fixed_floor(bt,v)


def advance(x):
    a=x if x.y else START
    raw=open_crown(a.y)+ty.GROUP+(6,)
    return Pair(crown(raw),cm.next_theta_bt(a.b))


def rows_ok(t):
    return st.ordered(t) and st.standard(st.rows(t))


def static_bt(t):
    if not t:return ()
    v=t[1][0][1]if len(t)>1 and t[1]else ()
    # 闭高度段内直接挂回。更高处也先试同样的裸装入，再检验。
    s=cm.floor_bt(v)
    if s and t==sb.tag(s):return s
    b=tuple(tuple((p,sb._mount(h,j,j+1))for p,h in c)for j,c in enumerate(t))
    if bt_standard(b)and cm.table_bt(b)==t:return b
    return cm.from_table_bt(t)


@lru_cache(maxsize=4096)
def theta_bt(b):
    if not b:return ()
    a=fixed_floor(True,b)
    x=blocks.split_bt(b,check=False)
    h=a or cm.U
    if x[0]==(a or cm.ONE):x=x[1:]
    for term in x:
        h=th.lift(h,eps.log_bt(term,check=False))
    if bt_standard(h)and cm.is_fixed_bt(h)and cm.index_bt(h)==b:return h
    return cm.theta_bt(b)


def phi_theta(a):
    return Pair(ty.theta(a.y),theta_bt(a.b))


def material(g):
    if not rows_ok(g):raise ArithmeticError("不是标准静态前缀")
    return static_bt(g)


def fill(g):
    y=tuple(tuple((p,z.y)for p,z in c)for c in g)
    b=tuple(tuple((p,z.b)for p,z in c)for c in g)
    t=sy.materialize(y)
    return Pair(t,material(b))


def vicinity(t,bt=False,*,check=True,anchors=(),layer=None):
    """静态、Θ、右路幂闭包。返回两个系统的切口。"""
    floor=fixed_floor if layer is None else layer.fixed_floor
    step=advance if layer is None else layer.advance
    top=tuple(t)
    if check and not (bt_standard if bt else wy.standard)(top):
        raise ValueError("输入须在完整标准域中")
    extra=tuple(sorted(set(anchors),key=lambda p:p.y))
    if check:
        prev=old=()
        for a in extra:
            if not (a.y>old and a.b>prev and wy.standard(a.y) and bt_standard(a.b)
                    and a.y and floor(True,a.b)==a.b
                    and floor(False,a.y)==a.y):
                raise ValueError("附加表须为严格保序的已知本层固定点对")
            prev,old=a.b,a.y

    def base_case(x):
        q=db.bounds(x,bt,check=False)
        u=Pair(q.above.y(),q.above.bt())
        if q.exact:return hit(u)
        g=di.Interior(q.above)
        cap=endpoint(g)
        if x==cap.at(bt):return hit(cap)
        if x>cap.at(bt):
            lb=floor(True,cap.b)
            if lb not in (cap.b,()):
                h=db.read(lb,True)
                if h is None:raise ArithmeticError("未在早根块重建共同基点")
                ly=h.y()
            else:ly=cap.y if lb else ()
            last=Pair(ly,lb)
            return Between(step(last),u,False,(x,last,u))
        t,exact=price(g,bt,x)
        z=read(t)
        if not z.exact:return z.apply(lambda c:lift(g,c))
        a=lift(g,z.lower)
        if exact:return hit(a)
        b=lift(g,z.lower.add(ONE))
        return Between(step(a),b,False,(x,a,b))

    def fixed_case(x):
        before=after=None
        dynamic=getattr(anchors,'around',None)
        relevant=extra if dynamic is None else sorted(extra+dynamic(bt,x),key=lambda p:p.y)
        for a in relevant:
            if x<a.at(bt):
                after=a;break
            if x==a.at(bt):return hit(a)
            before=a
        z=base_case(x)
        if z.exact:return z
        lo,hi=z.lower,z.upper
        if before and lo.at(bt)<=before.at(bt):lo=step(before)
        if after and after.at(bt)<hi.at(bt):hi=after
        return Between(lo,hi,False,z.gap)

    @lru_cache(maxsize=None)
    def read(x):
        if not x:return hit(ZERO)
        if x<=START.at(bt):
            return hit(Pair(low.from_BT(x,check=False),x)if bt else Pair(x,low.to_BT(x,check=False)))
        dynamic=getattr(anchors,'around',None)
        if dynamic:
            for a in dynamic(bt,x):
                if a.at(bt)==x:return hit(a)
        if base_floor(bt,x)==x:
            if layer is not None:
                r=layer.degree(bt,x)
                if r is None:return fixed_case(x)
                return layer.period(bt,x,r,read)
            v=first_index(bt,x)
            if v==x:return fixed_case(x)
            if not v<x:raise ArithmeticError("Θ 下标未下降")
            return read(v).apply(phi_theta)
        form=(cm.table_bt if bt else cm.table_y)(x)
        rows=()
        for c in form:
            q=()
            for p,y in c:
                if not y<x:raise ArithmeticError("静态表支撑未降低")
                s=read(y)
                if not s.exact:
                    return s.apply(lambda z:fill(rows+(q+((p,z),),)))
                q+=((p,s.lower),)
            rows+=(q,)
        return hit(fill(rows))

    ans=read(top)
    if check:
        if ans.exact:
            if ans.lower.at(bt)!=top:raise ArithmeticError("恢复输入失败")
        elif not(ans.lower.at(bt)<=top<ans.upper.at(bt)):
            raise ArithmeticError("位置估计不含输入")
        for z in {ans.lower,ans.upper}:
            if not (bt_standard(z.b) and wy.standard(z.y)):
                raise ArithmeticError("端点未通过标准性")
    return ans


def translate(t,bt=False,*,check=True,anchors=(),layer=None):
    t=tuple(t)
    info=vicinity(t,bt,check=check,anchors=anchors,layer=layer)
    if info.lower.at(bt)!=t:raise ValueError("输入在本类的两个已配端点之间")
    return info.lower.at(not bt)
