"""所有分组的共同读法和与基准点的比较。"""
from __future__ import annotations
from functools import lru_cache
from experimental import three,fork_prefix as fp
from experimental.double_single import Fusion
from experimental.single_double import OpenFork
from experimental.mixed_fork import Mix
from experimental.early_prices import Early,Edge
from experimental.fork_series import Series
from experimental.crest_fork import Crest
from experimental.crest_levels import Levels
from experimental.fork_tail import Tail
from experimental.fan import Fan
from experimental.fan_drop import Drop as Return
from experimental.spine import Spine
from experimental.tip_again import Tip,TipPath
from experimental.fork_forest import Forest,Exit
from experimental.repeated_tip import Repeat,After
from experimental.tip_row import TipRow,maximum
from experimental.fork_rows import Row
from experimental.single_rows import OneList
from full import weak_y as w, grades as gr


def from_table(a,d):
    if d<0 or len(a)<3:return None
    if len(a)==3:
        try:t=three.Three(d+3,w.decode(a)[-1])
        except ValueError:pass
        else:
            if fp.in_range(t)and t.table()==a:return t
    try:return Series.read_table(a,d)
    except ValueError:pass
    if not a[-1]or not a[-1][-1]:return None
    if len(a)>=4:
        for family in (Crest,Levels,Fan,Return,Spine):
            try:item=family.read_table(a)
            except (ValueError,IndexError):item=None
            if item is not None and (family!=Spine or not item.steps[0].plain):return item
        t=Tail.read_table(a,d)
        if t is not None:return t
    if len(a)>=4:
        mix=Mix.read_table(a)
        if mix is not None:return mix
    last=a[-1]
    if len(a)==4 and len(last[1])==2 and len(last[2])==3:
        try:v=OpenFork(d,w.degree(last[1]),last[2][0][2]-1,w.degree(last[2]),w.degree(last[0])-1)
        except ValueError:pass
        else:
            if v.table()==a:return v
    i=w.degree(last[0])
    v=None
    if len(last[-1])==3:
        try:v=Row(d,last[-1][0][2],tuple(w.degree(t)for t in last[1:]),i)
        except ValueError:pass
    elif len(last[-1])==2:
        try:v=OneList(d,tuple(w.degree(t)for t in last[1:]),i)
        except ValueError:pass
    if v is not None and v.table()==a:return v
    if len(a)>=4 and len(last[1])==3:
        m=1
        while m<len(last) and len(last[m])==3:m+=1
        try:v=Fusion(d,last[1][0][2]-1,tuple(w.degree(t)for t in last[1:m]),
                     tuple(w.degree(t)for t in last[m:]),i-1)
        except ValueError:return None
        if v.table()==a:return v


def from_form(f):
    if len(f)<3:return None
    if len(f)==3:
        u=three.read_form(f)
        if fp.in_range(u):return u
    try:return Series.read_form(f)
    except ValueError:pass
    if len(f)==3 and f[1] and len(f[2])>=2:
        try:return Row.read_form(f)
        except ValueError:pass
    for family in (Crest,Levels,Mix,OneList,Fusion,OpenFork,Tail,Fan,Return,Spine):
        try:u=family.read_form(f)
        except (ValueError,IndexError):u=None
        if u is not None and (family!=Spine or not u.steps[0].plain):return u


@lru_cache(maxsize=1024)
def read(bt,t):
    if len(t)<3:return None
    if not bt and len(t)==4 and t[1]>=2 and t[2]==t[1]+1 and 1<=t[3]<=maximum(t[1]):return TipRow(t[1],t[3])
    if bt:
        if len(t) in (3,4) and t[1]:
            q=TipRow.read_form(gr.encode(t,check=False))
            if q is not None:return q
        if not t[1] or len(t[1])<2:return None
        data=gr.encode(t,check=False)
    else:
        if t[1]<3 or t[2]<=t[1]:return None
        data=w.encode(t,check=False)
    for typ in (Tip,Repeat,After,TipPath,Forest,Exit):
        try:u=typ.read_form(data)if bt else typ.read_table(data)
        except (IndexError,ValueError):u=None
        if u is not None:
            if isinstance(u,TipPath)and not u.positive:continue
            if isinstance(u,Forest)and len(u.blocks)==1 and not u.leaves:continue
            return u
    if not bt:
        if t[1]<3 or t[2]<=t[1]:return None
        return from_table(data,t[1]-3)
    if not t[1]or len(t[1])<2 or not t[2]or t[2][0][0]!=1:return None
    return from_form(data)


@lru_cache(maxsize=1024)
def lift(bt,t,v):
    head=v[:-1]
    if not head or v[-1]<1 or len(t)<3:return None
    if bt or len(t)==len(head)+3:
        z=Edge(v)
        if z.at(bt)==t:return z
    z=Early.read(bt,t,v)
    if z is not None:return z
    try:
        if bt:
            f=gr.encode(t,check=False)
            a=fp.peel_bt(f,head)
            if not a[1] or len(a[1])<2 or a[2][0][0]!=1:return None
            z=from_form(a)
            if z is None or z.d!=v[-1]-1:return None
            if isinstance(z,Return) and z.case=="bare":return None
            b=fp.Lift(head,z)
            if b.form()==f:return b
        else:
            a=w.encode(t,check=False)
            if len(a)<len(v)+2:return None
            core=fp.peel_y(a,head)
            if not core[1][0] or not core[2][1]:return None
            z=from_table(core,v[-1]-1)
            if z is None:return None
            if isinstance(z,Return) and z.case=="bare":return None
            b=fp.Lift(head,z)
            if b.table()==a:return b
    except ValueError:return None


def tag(q):
    if isinstance(q,TipRow):return "tip_row",q.a,q.c
    if isinstance(q,Repeat):return "repeat_tip",q.d,q.r
    if isinstance(q,After):return "after_tip",q.d
    if isinstance(q,Tip):return "tip_again",q.d,q.e
    if isinstance(q,TipPath):return "tip_path",q.label()
    if isinstance(q,Exit):return "fork_forest_limit",q.label()
    if isinstance(q,Forest):return "fork_forest",q.label()
    if isinstance(q,Spine):return "spine",q.label()
    if isinstance(q,Return):return "fan_return",q.label()
    if isinstance(q,Fan):return "fan",q.label()
    if isinstance(q,Tail):return "fork_tail",q.source.label(),q.degrees,q.head
    if isinstance(q,Crest):return "crest_fork",q.label()
    if isinstance(q,Levels):return "crest_levels",q.label()
    if isinstance(q,Mix):return "shared_fork",q.label()
    if isinstance(q,Early):return "early",q.levels,q.cut,q.m,q.r
    if isinstance(q,Edge):return "early_tip",q.levels
    if isinstance(q,OpenFork):return "nested_names",q.d,q.t,q.h,q.k,q.r
    if isinstance(q,fp.Lift):return "fork_prefix",q.head,tag(q.core)
    if isinstance(q,three.Three):return "three",q.a,q.b,*q.spec()
    if isinstance(q,Fusion):return "fusion",q.d,q.h,q.tail,q.low,q.r
    if isinstance(q,Series):return "fork_series",q.label()
    if isinstance(q,OneList):return "one_list",q.d,q.hs,q.i
    return "fork_row", q.d,q.j,q.inner,q.i


def pair(bt,t):
    v=read(bt,t)
    if v is not None:return v.at(not bt),tag(v)


def show(v,small=True):
    from low import bridge as low
    y=v.y()
    f=v.form()
    if not w.standard(y)or v.table()!=w.encode(y,check=False):
        raise ValueError("该组不在 Y 端的标准范围")
    b=three.compact(f)if small else low.show_bt(gr.decode(f))
    return dict(y=low.show_y(y),bt=b,parameters=tag(v),exact=True)
