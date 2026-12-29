"""复制区间内所有已获纸面推导的分界。"""
from __future__ import annotations
from math import comb

from experimental import dormant,dormant_diagonal as tagged
from experimental.active_points import Active, locate_active
from experimental.strong_anchors import I,K
from experimental.relay_rows import identify, locate_relay
from experimental import m_scale,subrelay,zero_layers as zr,flat_words as flat, single_packet,m_tariff
from full import fork_cuts,interior, nested_fees as nf, diagonal_power as dp, frames, closed_fees as fees, flat_cuts as fc, pure_cuts as pc
from experimental import direct_switch as ds,three,direct_bounds as db, direct_words as direct
from functools import lru_cache
from experimental import v_pair_branches as vb
from experimental.v_pair import cost


def y_point(d):
    if type(d)is not int or d<0:raise ValueError("档号要求非负")
    a=d+3
    h=comb(a+2,3)-a+1
    return 1,a,h,h+1,2,a+2,a+2+h,a+2+2*h


def v_point(d):
    y_point(d)
    a=d+3
    return (1,a,a+1,2,a+2,2*a+2)


def v_bounds(d):
    y_point(d)
    t=Active((d+1,)).bt() if d else ((),((0,I(1)*2),))
    return t,t


def bt_bound(d):
    y_point(d)
    return Active((d+1,),1).bt() if d else ((),((0,K(1,0)),(0,I(1)*2)))


A0=y_point(0)
B0=bt_bound(0)


def high_cut(bt,d,r):
    """r=0 为 K 后一裸，r=1 为 M[d]。"""
    if type(d)is not int or d<0 or r not in (0,1):
        raise ValueError("这里要求 d 非负且 r 为 0 或 1")
    if r:return m_tariff.bound(d) if bt else m_scale.standard(d)
    if bt:return (),((0,K(1,1)*d+K(1,0)),(0,()))
    return single_packet.point(d)


def segment(bt,t):
    return tagged.locate(bt,t)



def branch_at(bt,d,k,j):
    return (vb.mark if bt else vb.point)(d,k,j)


def branch_location(bt,t,d,k):
    """在第 k 个活跃点之前找最大正支。t 必须严格早于该点。"""
    if not 1<=k<=d:return (0,False)
    lo=0
    if bt:
        j=0
        for x,c in enumerate(t[1:],1):
            if c!=cost(d,k,x,x-1):break
            j+=1
        if not j:return (0,False)
        u=vb.mark(d,k,j)
        return (j,t==u)if u<=t else (j-1,False)
    # 正支互为真前缀。先量实际公共部分，避免仅因无关后缀很长就生成巨大的复制串。
    stop=max(1,(len(t)-5)//2+1)
    hi=1
    while hi<stop:
        x=vb.point(d,k,hi)
        if x>t:break
        lo=hi
        if x==t:return lo,True
        hi=min(stop,2*lo)
    while lo+1<hi:
        j=(lo+hi)//2
        x=vb.point(d,k,j)
        if x<=t:
            if x==t:return j,True
            lo=j
        else:hi=j
    return lo,False


def after_active(bt,t,base,k):
    if k==base.levels[-1]-1:return locate_relay(bt,t,base)
    return subrelay.locate_cascade(bt,t,base,k)


def secondary(bt,t,base,k):
    try:
        if k==base.levels[-1]-1:return identify(bt,t)
        return subrelay.identify(bt,t)
    except ValueError:return None


def is_direct_limit(bt,t):
    if len(t)<3:return False
    if bt:
        return len(t[-1])==1 and not t[-1][0][1] and t[-1][0][0] and direct.read(t[:-1],True) is not None
    if t[-1]<3:return False
    from full import weak_y as wy
    return direct.read(wy.step(t,1,check=False)) is not None


@lru_cache(maxsize=1536)
def match(bt,t,base):
    """base 是同侧最大的不高于 t 的复制点，t 不是它本身。"""
    v,r=base.levels,base.copies
    if len(v)==1 and v[0] and r<=1 and (len(t)>=3 if bt else len(t)>=4 and t[2]>t[1]+1):
        from full.lower_row import Bundle,Batch
        if not bt or t[1] and t[1][0][1]:
            item=Bundle.read(bt,t)
            if item:
                return item.at(not bt),("bundle",item.a,item.items,item.leaf)
            item=Batch.read(bt,t)
            if item:return item.at(not bt),("batch",item.a,item.items,item.copies,item.leaf)
        if len(t)==4 and (not bt and t[-1]==t[-2]+1 or bt and t[-1]==((2,()),)):
            from full.third_repeat import Equal
            item=Equal.read(bt,t)
            if item and not item.m:
                return item.at(not bt),("bundle_tip",item.a,item.b)
    if len(v)==1 and v[0]>1 and not r and (
        bt and 2<=len(t)<=4 and t[1] and t[1][0][1]
        or not bt and len(t)==4 and t[2]>t[1]+1 and t[3]>t[2]+1
    ):
        from experimental.paid_four import Paid
        item=Paid.read(bt,t)
        if item:return item.at(not bt),("paid_four",item.a,item.b,item.c,item.fam[0])
    if r and len(v)==1 and v[0]:
        from full.plateau import Plateau,Run
        if len(t) in ((r+2,r+3)if bt else (r+3,)):
            z=Plateau.read(bt,t)
            if z:return z.at(not bt),("plateau",z.D,z.r,z.c)
        if len(t)>=(r+2 if bt else r+4):
            z=Run.read(bt,t)
            if z:return z.at(not bt),("plateau_repeat",z.D,z.r,z.g,z.copies)
    if r and len(v)>1 and v[-1]:
        from full.plateau_head import Head,Spread
        if len(t)==(r+2 if bt else len(v)+r+2):
            u=Head.read(v,r,bt,t)
            if u:return u.at(not bt),("plateau_head",v,r,u.c)
        if len(t)>=(r+2 if bt else len(v)+r+3):
            u=Spread.read(v,r,bt,t)
            if u:return u.at(not bt),("plateau_spread",v,r,u.g,u.copies)
    if v and v[-1] and (r or len(v)>1) and (len(t) in (r+2,r+3) if bt else len(t)==len(v)+r+2):
        from full.copied_digit import DigitRow
        row=DigitRow(v,r)
        if bt:
            from full.grades import encode
            c=row.read_form(encode(t,check=False))
        else:
            c=t[-1] if row.begin<=t[-1]<=row.end and t[:-1]==row.upper[:-1] else None
        if c is not None:return row.at(not bt,c),("copied_digit",v,r,c)
    if len(v)==2 and v[0] and not v[-1] and not r and (2<=len(t)<=6 if bt else len(t)==4):
        from .four import Four
        q=Four.read(bt,t)
        if q and q.status=="zero":return q.at(not bt),("direct_zero",q.a,q.c)
    if len(v)>=2 and v[-1] and not r and len(t)>=(3 if bt else len(v)+2):
        from experimental.direct_hot import identify as read_hot
        try:h=read_hot(bt,t)
        except (IndexError,ValueError,ArithmeticError,TypeError):h=None
        if h and h.levels==v:return h.at(not bt),("direct_hot",v,h.k,h.m)
        from experimental.direct_seam_wide import identify as read_seam
        try:h=read_seam(bt,t)
        except (IndexError,ValueError,ArithmeticError,TypeError):h=None
        if h:return h.at(not bt),("direct_seam",v,type(h).__name__)
        from experimental.direct_pivot import recognize as read_pivot
        try:h=read_pivot(bt,t)
        except (TypeError,ArithmeticError,ValueError,IndexError,StopIteration,AssertionError):h=None
        if h and h.at(bt)==t:return h.at(not bt),("direct_pivot",v,h.a)
        from experimental.direct_gate import recognize_gate
        try:h=recognize_gate(bt,t)
        except (TypeError,ArithmeticError,ValueError,IndexError,StopIteration,AssertionError):h=None
        if h and h.at(bt)==t:return h.at(not bt),("direct_gate",v,h.a)
        if not bt or len(t)>=5:
            from experimental.direct_shadow_mix import identify as shadow
            from experimental.direct_shadow_root import identify as rooted
            for read in (shadow,rooted):
                try:h=read(bt,t)
                except (TypeError,ArithmeticError,ValueError,IndexError,StopIteration):h=None
                if h and h.at(bt)==t:return h.at(not bt),("direct_shadow",v,type(h).__name__)
    if len(v)==2 and not r and len(t)==(5 if bt else 4):
        from experimental.direct_user import Visit
        u=Visit.read(bt,t)
        if u:return u.at(not bt),("direct_user",u.a,u.t,u.b)
    if len(t)>=5 and (bt and len(t[-1])>=2 and t[-1][-1]==(len(t)-2,()) or not bt and t[-1]>t[-2]+1):
        from experimental.outer_loop import OuterLoop
        try:u=OuterLoop.read(bt,t)
        except (ArithmeticError,ValueError,IndexError):u=None
        if u:return u.at(not bt),("outer_loop",u.V)
    if (bt and (len(t)>=5 and t[-1] and t[-1][-1][1]==() or len(t)==2 and r==1) or
         not bt and len(t)>=5 and t[-1]>t[-2]+1):
        from experimental.nested_chain import NestedChain
        from experimental.same_chain_tables import Tables
        from experimental.same_chain import SameChain
        lift=(r==1 and len(v)==1 and v[0] and (len(t)==2 if bt else len(t)>=11 and t[4:6]==(2,v[0]+4)))
        for rule in ((Tables,NestedChain) if lift else (NestedChain,)):
            try:u=rule.read(bt,t)
            except (ArithmeticError,ValueError,IndexError,TypeError):continue
            if u.at(bt)==t:return u.at(not bt),("same_charge",rule.__name__,u.k)
        if not lift and ((bt and len(t)>5 and t[-1][-1][0]==len(t)-2) or (not bt and len(t)>5 and 2 in t)):
            try:u=SameChain.read(bt,t)
            except (ArithmeticError,ValueError,IndexError,TypeError):u=None
            if u and u.at(bt)==t:return u.at(not bt),("same_charge","chain",u.extra)

    if r==1 and len(v)==1 and v[0]:
        from experimental.ridge_line import RidgeLine,RepeatBlocks
        if len(t) in ((3,4)if bt else (4,)):
            z=RidgeLine.read(bt,t)
            if z is not None:return z.at(not bt),("ridge_row",z.a,z.c)
        blocks=RepeatBlocks.read(bt,t)
        if blocks:return blocks.at(not bt),("ridge_blocks",blocks.a,blocks.m,blocks.next_leaf)
    if r and v and v[-1] and len(t)>=(r+2 if bt else r+len(v)+2):
        m=len(t)-r-(0 if bt else len(v))
        if bt or t[-1] in (t[-2],t[-2]+1):
            from experimental.dormant_copy import Leaf
            choices=(m,0) if m==(3 if bt else 2) else (m,)
            for count in choices:
                p=Leaf(v,r,count)
                if p.at(bt)==t:return p.at(not bt),("copy_leaf",v,r,count)

        from experimental.global_middle import identify as read_shift
        try:
            p=read_shift(bt,t)
        except (ArithmeticError,ValueError,IndexError):
            p=None
        if p and p.levels==v and p.copies==r and p.at(bt)==t:
            return p.at(not bt),("global_middle",v,r,p.local.i,p.stop)
    if r and v and v[-1] and len(t)>=(r+3 if bt else r+len(v)+2):
        if len(t)==(r+3 if bt else len(v)+r+2):
            from experimental.cold_exit import Cold
            p=Cold(v,r)
            if p.at(bt)==t:return p.at(not bt),("cold_exit",v,r)
        if len(t)==(r+3 if bt else len(v)+r+2):
            from experimental.cooled import identify as read_thaw
            try:p=read_thaw(bt,t)
            except (ArithmeticError,ValueError,IndexError,TypeError,AssertionError):p=None
            if p and p.levels==v and p.r==r and p.at(bt)==t:
                return p.at(not bt),("cooled",v,r,p.stop)
        from experimental.early_global import identify as read_early
        try:p=read_early(bt,t)
        except (ArithmeticError,ValueError,IndexError):p=None
        if p and p.levels==v and p.r==r and p.at(bt)==t:
            return p.at(not bt),("early_global",v,r,type(p).__name__)
        from experimental.global_fork import identify as parse_rooted
        try:
            p=parse_rooted(bt,t)
        except (ArithmeticError,ValueError,IndexError):
            p=None
        if p and p.levels==v and p.copies==r:
            return p.at(not bt),("global_fork",v,r,p.local.case,p.local.i)
    if r and v and v[-1] and (len(t)==r+2 if bt else len(t)>=len(v)+r+2 and t[-1]>1):
        from full.return_rows import Relay as Return
        row=Return.read(bt,t,check=False)
        if row and row.levels==v and row.copies==r and (row.limit is not None or len(row.groups)>1):
            return row.at(not bt),("return_rows",v,row.groups,row.stop,row.limit)
        from experimental.middle_relay import identify as read_mid
        try:
            p=read_mid(bt,t)
        except (ArithmeticError,ValueError,IndexError):
            p=None
        if p and p.levels==v and p.copies==r:
            return p.at(not bt),("middle",v,r,p.inner,p.stop)
    if r and v and v[-1]>=2 and (len(t)==r+2 if bt else len(t)>=len(v)+r+3):
        from experimental.middle_active import identify as read_joint
        try:
            p=read_joint(bt,t,base)
        except (ArithmeticError, ValueError, IndexError):
            p=None
        if p:return p.at(not bt),("middle_active",v,r,p.grade,p.inner,p.stop)
    if r==1 and len(v)==1 and v[0]:
        if len(t)==(2 if bt else 11):
            from experimental.lifted_back import LiftedBack
            try:p=LiftedBack.read(bt,t)
            except (ValueError,ArithmeticError,IndexError):p=None
            if p and p.d+1==v[0]:return p.at(not bt),("lifted_back",p.d,p.first)
        if (bt and len(t)==2) or (not bt and len(t)>11 and t[4:6]==(2,v[0]+4)):
            from experimental.lifted_shelf import Shelf
            try:p=Shelf.read(bt,t)
            except (ValueError,ArithmeticError,IndexError):p=None
            if p and p.d+1==v[0]:return p.at(not bt),("lifted_shelf",p.d,p.first,len(p.before))
        if (bt and len(t)==2) or (not bt and len(t)>=11 and t[4:6]==(2,v[0]+4)):
            from experimental.lifted_loop import Loop
            try:p=Loop.read(bt,t)
            except (ValueError,ArithmeticError,IndexError):p=None
            if p and p.d+1==v[0]:return p.at(not bt),("lifted_loop",p.d,p.first,len(p.before))
        from full import second_intervals
        p=second_intervals.match(bt,v[0]-1,t)
        if p:
            if hasattr(p,"row"):return p.at(not bt),("second_diagonal",p.d,p.first,p.row)
            return p.at(not bt),("second_tree",p.d,p.first,len(p.rows))
        b=second_intervals.into_tree(bt,v[0]-1,t)
        if b and b.exact:return b.convert(),("second_limit",v[0]-1,b.below.offset)
    if not r and len(v)==1 and v[0]>=2 and len(t)>=(3 if bt else 4):
        from experimental.isolated_three import Isolated
        from experimental.isolated_relay import Rows
        u=Isolated.read(bt,t)
        if u is not None:return u.at(not bt),("isolated_three",u.levels,u.local.a,u.local.b)
        u=Rows.read(bt,t)
        if u is not None:return u.at(not bt),("isolated_relay",u.levels,u.D,u.inner,u.plus)
    if ((bt and (len(t)>=3 or len(t)==2 and r==1)) or
        (not bt and len(t)>=4 and t[-1]>1)):
        from experimental.charged_tip import Tip
        if not bt or len(t)==2 or len(t[-1])>=2 and t[-1][-1][1]:
            try:p=Tip.read(bt,t)
            except (ValueError,IndexError,ArithmeticError,TypeError):p=None
            if p and p.at(bt)==t:return p.at(not bt),("charged_tip",p.inner,p.W)
            from experimental.visible_tip import Tip as Visible
            try:p=Visible.read(bt,t)
            except (ValueError,IndexError,ArithmeticError,TypeError):p=None
            if p and p.at(bt)==t:return p.at(not bt),("visible_tip",p.inner,p.W)
        from experimental.positive_plateau import Right
        try:p=Right.read(bt,t)
        except (ValueError,IndexError,ArithmeticError,TypeError):p=None
        if p and p.at(bt)==t:return p.at(not bt),("right_plateau",p.inner)
    if not r and v and v[0]:
        if t==dp.high(bt,v):
            return dp.high(not bt,v),("cross_power",v)
    if len(v)==1 and v[0] and r<=1 and len(t)>=(3 if bt else 5):
        if bt and t[1] and t[1][0][1] or not bt and t[2]>t[1]+1:
            from experimental.deep_tree import DeepTree
            p=DeepTree.read(bt,t)
            if p:return p.at(not bt),("deep_tree",p.label())
            from experimental.deep_tail import Tail as DeepTail
            p=DeepTail.read(bt,t)
            if p:return p.at(not bt),("deep_tail",p.label())
            from experimental.deep_flat import Packed
            p=Packed.read(bt,t)
            if p:return p.at(not bt),("deep_flat",p.label())
    if len(v)==1 and v[0] and not r:
        if len(t)>=(3 if bt else 5):
            from experimental.sibling_crest import Crest as SignedCrest
            u=SignedCrest.read(bt,t)
            if u:return u.at(not bt),("sibling_crest",u.label())
        if len(t)>=4 and (bt and t[-1] and t[-1][-1]==(0,()) or not bt and t[-1]==t[-2]):
            from experimental.sibling import Siblings
            u=Siblings.read(bt,t)
            if u:return u.at(not bt),("siblings",u.label())
        if len(t)>=(4 if bt else 5):
            from experimental.fork_ladder import ForkLadder
            p=ForkLadder.read(bt,t)
            if p:return p.at(not bt),("fork_ladder",p.label())
            from experimental.sibling_prefix import SiblingPrefix
            u=SiblingPrefix.read(bt,t)
            if u:return u.at(not bt),("sibling_prefix",u.label())
            from experimental.sibling_path import Path
            u=Path.read(bt,t)
            if u:return u.at(not bt),("sibling_path",u.label())
            from experimental.fork_tree import ForkTree
            p=ForkTree.read(bt,t)
            if p:return p.at(not bt),("fork_tree",p.label())
            from experimental.path_tree import PathTree
            p=PathTree.read(bt,t)
            if p:return p.at(not bt),("path_tree",p.label())
        val,e=three.locate(bt,t,v[0]+2)
        if e and val.a+1<val.b<=val.top-2*val.d-2:
            return val.at(not bt),("three",val.a,val.b,*val.spec())
        if len(t)>=(2 if bt else 7):
            from experimental.root_packets import Packet
            from experimental import root_powers as rp
            if t==rp.limit(bt,v[0]-1):return rp.limit(not bt,v[0]-1),("root_cross",v[0]-1)
            packet=Packet.read(bt,t)
            if packet is not None:
                return packet.at(not bt),("root_packets",packet.label())
        hit=fork_cuts.pair(bt,t)
        if hit is not None:return hit
    if len(v)>1 and v[-1] and not r:
        lifted=fork_cuts.lift(bt,t,v)
        if lifted is not None:return lifted.at(not bt),fork_cuts.tag(lifted)
    k,hit=locate_active(bt,t,base)
    if hit:
        q=Active(v,r,k)
        return q.at(not bt),("active",v,r,k)
    if k:
        q=secondary(bt,t,base,k)
        if q is not None:
            if isinstance(q,subrelay.Crest):
                return q.at(not bt),("crest",v,r,k)
            return q.at(not bt),("relay",v,r,k,q.inner,q.plus)
    if v and not k:
        if r and v[-1]:
            a,_,exact=pc.locate(bt,t,v,r)
            if exact:return a.at(not bt),("pure",v,r,getattr(a,"step",None))
            hit=frames.status(bt,t,v,r)
            if hit is not None:return hit
        if len(v)==1 and v[0] and not r and high_cut(bt,v[0]-1,r)==t:
            return high_cut(not bt,v[0]-1,r),("pure" if r else "single_bare",v[0]-1)
        if v[-1]:
            try:q=zr.identify(bt,t)
            except ValueError:pass
            else:return q.at(not bt),("bare_row",v,r,getattr(q,"m",None))
        if r==1 and len(v)==1 and v[-1]>=1:
            hit=nf.match(bt,v[-1]-1,t)
            if hit is not None:return hit
            for cut,key in [(fees.Shared.root,"two_names"),(fees.Shared.first,"shared_two")]:
                if cut(bt,v[-1]-1)==t:return cut(not bt,v[-1]-1),(key,v[-1]-1)
    if r or not v:return None
    if not k:
        swap=ds.which(t,bt)
        if swap is not None:
            return (swap.y()if bt else swap.bt()),("last_parent",swap.x)
        q=flat.read(t,bt)
        if q is not None:return q.at(not bt),("flat",q.rows)
        tree=direct.read(t,bt)
        if tree is not None:return tree.at(not bt),("direct_tree",tree.rows)
        g,_,hit=fc.locate(bt,t,v,verify=True)
        if hit:return g.at(not bt),("flat",g.rows,g.tip)
        if bt or 2 in t:
            data=interior.locate(bt,t)
            if data is not None and data[2] and data[1] is None:
                return interior.high(not bt,data[0]),("interior_cap",data[0].x)
        if is_direct_limit(bt,t):
            q=db.supremum(db.bounds(t,bt,check=False))
            if q.at(bt)==t:return q.at(not bt),("direct_limit",q.offset)
    if len(v)!=1 or v[0]==0:return None
    d=v[0]-1
    if k<d:
        j,is_branch=branch_location(bt,t,d,k+1)
        if is_branch:return branch_at(not bt,d,k+1,j),("active_branch",d,k+1,j)
    if not d and t==(v_bounds(0)[0]if bt else v_point(0)):
        return (v_point(0)if bt else v_bounds(0)[0]),("six",0)
    if d and not k:
        for cut,key in [(fees.root,"outer_name"),(fees.after,"outer_name_I"),(fees.first,"closed_two")]:
            if cut(bt,d)==t:return cut(not bt,d),(key,d)
    return None


def compare(y,b,base):
    """同一复制区间内的比较。先看端点，再递归比较闭材料。"""
    from full.calibrated import compare as rec
    v,r=base.levels,base.copies
    if not v:return None
    for bt,t,u in [(True,b,y),(False,y,b)]:
        hit=match(bt,t,base)
        if hit is not None:
            other=hit[0]
            z=(other>u)-(other<u)
            return -z if bt else z
    if r and len(v)==1 and v[0]:
        from full.plateau import Plateau
        row=Plateau(v[0],r,1)
        i=row.neighbors(False,y)[0]
        j=row.neighbors(True,b)[0]
        if i!=j:return -1 if i is None or j is not None and i<j else 1
    elif r and v[-1]:
        from full.copied_digit import DigitRow
        row=DigitRow(v,r)
        i=row.neighbors(False,y)[0]
        j=row.neighbors(True,b)[0]
        if i!=j:return -1 if i is None or j is not None and i<j else 1
    if not r and len(v)==1 and v[0]:
        a=v[0]+2
        u,e=three.locate(False,y,a)
        t,f=three.locate(True,b,a)
        if u!=t:return -1 if u is None or t is not None and u<t else 1
        if e or f:return int(f)-int(e)
    i=0
    if v[-1]>=2:
        i,e=locate_active(False,y,base)
        j,f=locate_active(True,b,base)
        if i!=j:return 1 if i>j else -1
        if e or f:return int(f)-int(e)
        if i:
            g,e=after_active(False,y,base,i)
            h,f=after_active(True,b,base,i)
            if g is None or h is None:
                if g!=h:return 1 if h is None else -1
            elif g!=h:return 1 if g.at(False)>h.at(False) else -1
            elif e or f:return int(f)-int(e)
    if not r and not i and v[0]:
        low_y=y<dp.high(False,v)
        low_b=b<dp.high(True,v)
        if low_y!=low_b:return -1 if low_y else 1
        if low_y:
            s,e=dp.floor(False,v,y)
            u,f=dp.floor(True,v,b)
            z=rec(s,u)
            if z!=0:return z
            if e or f:return int(f)-int(e)
    if not r and not i:
        by=interior.locate(False,y)if 2 in y else None
        bb=interior.locate(True,b)if by is not None else None
        if bb is not None and by[0]==bb[0] and by[1] and bb[1]:
            z=rec(by[1],bb[1])
            if z!=0:return z
            if by[2] or bb[2]:return int(bb[2])-int(by[2])
        a=fc.locate(False,y,v)[0]
        c=fc.locate(True,b,v)[0]
        if a!=c:return 1 if a.y()>c.y() else -1
    if not i and v[-1]:
        g,e=zr.locate_bare(False,y,base)
        h,f=zr.locate_bare(True,b,base)
        if g!=h:
            if g is None or h is None:return -1 if g is None else 1
            return 1 if g.y()>h.y() else -1
        if e or f:return int(f)-int(e)
    if v[-1] and r and not i:
        z=pc.compare(y,b,v,r)
        if z is not None:return z
        z=frames.compare(y,b,v,r,rec)
        if z is not None:return z
    if len(v)!=1 or not v[0]:return None
    d=v[0]-1
    if r==1 and not i:
        z=nf.compare(d,y,b,rec)
        if z is not None:return z
    if not r and not i:
        from full import packet_intervals as pi
        z=pi.compare(d,y,b,rec)
        if z is not None:return z
        cut=high_cut(False,d,r)
        cap=high_cut(True,d,r)
        if y<cut and b>cap:return -1
        if y>cut and b<cap:return 1
    if not r and d and i<d:
        hy,ey=branch_location(False,y,d,i+1)
        hb,eb=branch_location(True,b,d,i+1)
        if hy!=hb:return 1 if hy>hb else -1
        if ey or eb:return int(eb)-int(ey)
    if not d and not r:
        cuts=((v_point(d),v_bounds(0)[0]),)
    elif r<2 and not i:
        lf=fees.Shared if r else fees
        cuts=tuple((z(False,d),z(True,d)) for z in (lf.first,lf.root))
    else:cuts=()
    for a,c in cuts:
        if y==a and b==c:return 0
        if y>=a and b<=c:return 1
        if y<=a and b>=c:return -1
    if (d or r) and r<2 and not i and lf.first(False,d)<y<lf.root(False,d):
        a,e=lf.floor(False,d,y)
        c,f=lf.floor(True,d,b)
        z=rec(a,c)
        if z!=0:return z
        if e or f:return int(f)-int(e)
    return None
