"""对角点及其上方两个完整字母段。依据 calibrated.md 中的纸面推导。"""

from __future__ import annotations
from functools import lru_cache

from full import barriers, double_code as dc, template_pair_rows as rows
from full import template_y_weak_epsilon as ep, weak_y as wy
from full.embedding import bt_standard
from full.fan import Inconsistent

from experimental import cnf_upper as cnf
from experimental import strong_crown as crown
from experimental.graded_trees import Outside
from experimental.diagonal import Point
from experimental import pure_front, closed_front, delta_letters as letters


def interval(bt,t):
    """标准非空输入所在的半开对角区间，校验两个端点的字面次序。"""
    if not t or not (bt_standard if bt else wy.standard)(t):
        raise ValueError("对角区间需要非空标准项")
    v=cnf.bt_height(t,check=False) if bt else cnf.height(t)
    f=cnf.left if bt else cnf.y_diagonal
    lo,hi=f(v),f(v+(0,))
    if not lo<=t<hi:raise Inconsistent("同侧对角区间判定失败")
    return v,t==lo


def locate(bt,t,*,check=True):
    """最大的不超过输入的复制点，以及是否恰为所找到的点。"""
    t=tuple(t)
    if check:
        v,_=interval(bt,t)
    elif not t:raise ValueError("空项没有对角点下界")
    else:v=cnf.bt_height(t,check=False) if bt else cnf.height(t)
    if not v:
        r=len(t)-1
    elif bt:
        s=0
        for j,c in enumerate(t[1:],1):
            if c!=cnf._letters(j,v):break
            s+=1
        if v[-1]==0:
            r=s-1
        else:
            r=s+int(Point(v,s+1).bt()<=t)
    else:
        n=len(v)
        a=wy.encode(t,check=False)
        h=wy.extend((),n-1,v[-1])
        r=0
        for x in range(n+1,len(t)):
            if a[x]!=a[n]+(h,)*(x-n):break
            r+=1
    point=Point(v,r)
    value=point.bt()if bt else point.y()
    if check:
        upper=Point(v,r+1)
        limit=upper.bt()if bt else upper.y()
        if not value<=t<limit:raise Inconsistent("复制点区间未覆盖")
    return point,value==t


def compare(y,b):
    """用共同分界比较。返回 -1, 0, 1 或 None。"""
    if not wy.standard(y) or not bt_standard(b):
        raise ValueError("需要双方标准项")
    if not y or not b:
        return int(bool(y))-int(bool(b))
    v,s=locate(False,y,check=False)
    w,t=locate(True,b,check=False)
    if v!=w:return 1 if v>w else -1
    if s or t:return int(t)-int(s)
    from low import bridge as core
    if y<=core.Y_MAX:
        if b>core.BT_MAX:return -1
        q=core.to_BT(y)
        return (q>b)-(q<b)
    if b<=core.BT_MAX:return 1
    return barriers.compare(y,b,v)


def to_relative(bt,x):
    return x if bt else crown.open_crown(x)


def to_standard(bt,t):
    return t if bt else crown.crown(t)


def sections(bt,w):
    """从码中截取低于 c 的末段，再截出紧靠 Θ 上面的那一段。"""
    c=closed_front.border(bt)
    u=rows.B_THETA if bt else rows.Y_THETA
    j=letters.border(bt)
    k=len(w)
    while k and w[k-1]<c:k-=1
    h=k
    while h and u<=w[h-1]<=j:h-=1
    return w[:h],w[h:k],w[k:]


def _anchor(bt,t):
    p,exact=locate(bt,t,check=False)
    return p if exact else None


def _simple_path(b):
    """末列变行公式只用纯字、单裸宿主和带一个裸早父的高度。"""
    for x,c in enumerate(b):
        z=(x,())
        for _,h in c:
            if not h:continue
            if any(t!=(z,z) for t in h[:-1]):return False
            last=h[-1]
            if not last or last[0]!=z or len(last)>2:return False
            if len(last)==2 and (last[1][1] or last[1][0]>x):return False
    return True


def translate(bt,t,*,check=True,known=None,superior=None):
    """known 是可选的已知初段，superior 是剩余 ε 点的可选外部对应。均以普通标准项作为输入。"""
    source,target=("bt","y")if bt else("y","bt")
    if check and not (bt_standard if bt else wy.standard)(t):raise Outside("输入不在标准域")
    info=[]
    @lru_cache(maxsize=None)
    def rec(x):
        if not x:return ()
        if x==(barriers.B0 if bt else barriers.A0):
            info.append(("ledge",0))
            return barriers.A0 if bt else barriers.B0
        v,hits=locate(bt,x,check=False)
        if hits:
            info.append(("copies",v.levels,v.copies) if v.copies else ("anchor",v.levels))
            return v.y() if bt else v.bt()
        hit=barriers.match(bt,x,v)
        if hit is not None:
            ans,kind=hit
            info.append(kind)
            return ans
        if known:
            out=known(bt,x)
            if out is not None:
                info.append(("initial",()))
                return out
        if x<=(letters.B_TOP if bt else letters.Y_TOP):
            info.append(("delta_letters",))
            return letters.get(bt).value(x)
        if len(x)>=(3 if bt else 5) and (not bt or all(x[1:])):
            from experimental.constant_path import Ribbon
            z=Ribbon.read(bt,x)
            if z is not None:
                info.append(("constant_path",z.label()))
                return z.at(not bt)
            if x[-1]==(((len(x)-2,()),) if bt else x[-2]+1) and len(x)>=5:
                from experimental.indexed_tip import Index
                try:
                    sl=Index.parse(x,bt)
                except (ValueError,IndexError):
                    pass
                else:
                    info.append(("indexed_tip",str(sl)))
                    return sl.at(not bt)
            if not bt or _simple_path(x):
                from experimental.terminal_path import Cut
                from experimental.tip_same import accepted,tip
                z=Cut.read(bt,x)
                if z and z.old.levels[0]:
                    kind=z.settings()[1]
                    if kind!="tip" or accepted(z.old) and z==tip(z.old):
                        info.append(("terminal_path",kind,z.old.label()))
                        return z.at(not bt)
        def sub(z):
            if not z<x:raise Inconsistent("反读的参数没有严格下降")
            return rec(z)
        if v.copies<=1 and len(v.levels)==1 and v.levels[0] and (
            bt and len(x)>=3 and len(x[1])==1 or not bt and len(x)>=4):
            from experimental import pure_siblings,mixed_siblings
            for model in (pure_siblings,mixed_siblings):
                q=model.read(bt,x)
                if not q:continue
                payload,end=q
                old=len(info)
                try:
                    items=tuple((d,sub(u)if u else ())for d,u in payload)
                    y=model.build(not bt,items,end)
                except (Outside,ValueError,IndexError,ArithmeticError):
                    del info[old:]
                    continue
                if model.read(not bt,y)==(items,end):
                    info.append((model.__name__.split(".")[-1],tuple(d for d,_ in payload),end))
                    return y
                del info[old:]
            from experimental import crown_tail
            q=crown_tail.read(bt,x)
            if q:
                entries,d,inner=q
                old=len(info)
                try:y=crown_tail.translate(x,bt,sub)
                except (Outside,ValueError,IndexError,ArithmeticError):
                    del info[old:]
                else:
                    info.append(("crown_tail",tuple(t for t,_ in entries),d,inner is None))
                    return y
        if not v.copies and len(v.levels)==1 and v.levels[0] and len(x)>=(3 if bt else 12):
            from experimental import root_material as rm
            found=rm.read(bt,x,v.levels[0]-1)
            if found is not None:
                h,t=found
                val=h.build(not bt,sub(t))
                info.append(("root_material",h.d,h.m))
                return val
            from experimental import root_powers as rp
            d=v.levels[0]-1
            q=rp.read(bt,d,x)
            if q:
                W,tail=q
                val=rp.build(not bt,d,tuple(map(sub,W)),sub(tail)if isinstance(tail,tuple)else tail,check=False)
                info.append(("root_power",d,len(W),isinstance(tail,tuple)))
                return val
        if not v.copies and len(v.levels)==1 and v.levels[0] and len(x)>=(3 if bt else 5):
            if v.levels[0]>1:
                from experimental.root_diagonal import Tagged as Charged
                col=Charged.read(bt,v.levels[0]-1,x)
                if col:
                    ans=col.convert(sub).at(not bt)
                    if bt or bt_standard(ans):
                        info.append(("root_diagonal",col.d,len(col.chart.rows),col.levels))
                        return ans
            from experimental.root_stairs import Stairs
            stair=Stairs.read(bt,v.levels[0]-1,x)
            if stair:
                ans=stair.convert(sub).at(not bt)
                if bt or bt_standard(ans):
                    info.append(("root_stairs",stair.d,len(stair.chart.rows),stair.k))
                    return ans
            from experimental.marked_flat import Pattern
            series=Pattern.read(bt,v.levels[0]-1,x)
            if series:
                ans=series.convert(sub).at(not bt)
                if bt or bt_standard(ans):
                    info.append(("marked_flat",series.d,len(series.chart.rows),series.rows))
                    return ans
            if len(x)>=(5 if bt else 7):
                from experimental.marked_trees import Family
                forest=Family.read(bt,v.levels[0]-1,x)
                if forest:
                    ans=forest.convert(sub).at(not bt)
                    if bt or bt_standard(ans):
                        info.append(("marked_tree",forest.d,len(forest.chart.rows),len(forest.rows)))
                        return ans
            if len(x)>=(4 if bt else 7):
                from experimental.varying_tree import Node as VarNode
                node=VarNode.read(bt,v.levels[0]-1,x)
                if node is not None:
                    ans=node.convert(sub).at(not bt)
                    if bt or bt_standard(ans):
                        info.append(("variable_tree",node.d,len(node.labels),len(node.rows)))
                        return ans
            from experimental.root_forest import Shapes
            shape=Shapes.read(bt,v.levels[0]-1,x)
            if shape is not None:
                ans=shape.convert(sub).at(not bt)
                if bt or bt_standard(ans):
                    info.append(("marked_forest",shape.d,len(shape.earlier),len(shape.rows)))
                    return ans
            if v.levels[0]>1:
                from experimental.mixed_roots import Chart as Grades
                h=Grades.read(bt,v.levels[0]-1,x)
                if h:
                    ans=h.convert(sub).at(not bt)
                    if bt or bt_standard(ans):
                        info.append(("varying_heads",tuple(row.d for row in h.rows)))
                        return ans
        if not v.copies and v.levels and v.levels[0] and x<barriers.dp.high(bt,v.levels):
            a,e=barriers.dp.floor(bt,v.levels,x)
            if e:
                inner=sub(a)
                info.append(("diagonal_power",v.levels))
                return barriers.dp.build(not bt,v.levels,inner)
        if not v.copies and (bt or 2 in x):
            data=barriers.interior.locate(bt,x)
            if data is not None and data[2]:
                g,t,e=data
                if t is None:return barriers.interior.high(not bt,g)
                value=barriers.interior.construct(not bt,g,sub(t))
                info.append(("interior",g.x))
                return value
        if v.copies==1 and len(v.levels)==1 and v.levels[0]:
            d=v.levels[0]-1
            from experimental.lifted_power import Package
            if (bt and len(x)==2)or(not bt and len(x)>=10 and x[4:6]==(2,d+5)):
                try:
                    packet=Package.read(bt,x)
                except (ArithmeticError,ValueError,IndexError):
                    packet=None
                if packet and packet.d==d:
                    ans=packet.map(sub).at(not bt)
                    if bt or bt_standard(ans):
                        info.append(("lifted_power",d,packet.first,packet.cross))
                        return ans
            cut=barriers.nf.materials(bt,d,x)
            if cut is not None:
                key,extra,count,mats,tail=cut
                value=barriers.nf.build(not bt,d,key,tuple(map(sub,extra)),count,tuple(map(sub,mats)),tail)
                info.append((key,d,count,len(extra),len(mats),tail))
                return value
        if v.copies and v.levels and v.levels[-1]:
            pieces=barriers.frames.materials(bt,x,v.levels,v.copies)
            if pieces is not None:
                h,mats,tail=pieces
                result=barriers.frames.build(not bt,h,tuple(map(sub,mats)),tail)
                info.append(("materials",h.levels,h.copies,h.number,len(mats),tail))
                return result
        if v.copies in (0,1) and len(v.levels)==1 and v.levels[0]>=2:
            fees=barriers.fees.Shared if v.copies else barriers.fees
            d=v.levels[0]-1
            if fees.first(bt,d)<x<fees.root(bt,d):
                s,exact=fees.floor(bt,d,x)
                if exact:
                    inner=sub(s)
                    info.append(("closed_fee",d,v.copies))
                    return fees.build(not bt,d,inner)
        alpha=ep.cnf(x,source)
        if not isinstance(alpha,ep.Atom):
            vs=set(ep.leaves(alpha))
            return ep.restore_cnf(alpha,target,{z:sub(z) for z in vs})
        original=to_relative(bt,x)
        w=dc.encode(bt,original)
        a,theta,low=sections(bt,w)
        if not theta and not low:
            if superior:
                info.append(("external",()))
                return superior(bt,x,sub)
            raise Outside("该高前缀还没有独立的对角标定")
        if a:
            leading=sub(to_standard(bt,dc.decode(bt,a)))
            b=dc.encode(not bt,to_relative(not bt,leading))
        else:b=()
        def batch(vs,is_theta):
            border=rows.bound(source,is_theta,three=True)
            alt=pure_front.right if is_theta else pure_front.translate
            mid=pure_front.star_border(bt)if is_theta else pure_front.border(bt)
            extended=closed_front.right if is_theta else closed_front.translate
            end=closed_front.star_border(bt)
            def transfer(d):
                if d<border:return rows.transfer(d,source,sub,theta=is_theta,three=True)
                if d<mid:return alt(d,bt,sub)
                if not is_theta or d<end:return extended(d,bt,sub)
                return letters.translate(d,bt,sub)
            return tuple(map(transfer,vs))
        z=b+batch(theta,True)+batch(low,False)
        info.append(("tail",(len(theta),len(low))))
        ans=to_standard(not bt,dc.decode(not bt,z))
        return ans
    result=rec(tuple(t))
    if check:
        if not (wy.standard if bt else bt_standard)(result):raise Inconsistent("反读输出未通过标准性")
        if translate(not bt,result,check=False,known=known,superior=superior)[0]!=tuple(t):
            raise Inconsistent("对角点和末段没有回读")
    return result,tuple(info)


def predict(y):
    return translate(False,y)[0]


def invert(b):
    return translate(True,b)[0]



def compatible(y,b):
    """已确认两边原生标准。反射稿若成立，同秩项必须满足这些切口。"""
    if not y or not b:return bool(y)==bool(b)
    key=locate(False,y,check=False)
    if key!=locate(True,b,check=False):return False
    return key[1] or barriers.compare(y,b,key[0]) in (None,0)
