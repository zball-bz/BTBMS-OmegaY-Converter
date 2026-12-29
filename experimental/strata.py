"""无界对角列、独立附高与递归双裸词的双向换算。见 strata.md。

本模块实现一组子序之间的匹配。全秩与子序秩须区分。
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from math import comb

from full import blocks, double_code as dc, graft_y as gy, ordinal_y as oy
from full import strong as st, template_y_weak_epsilon as ep, weak_y as wy
from full.embedding import bt_standard
from full.fan import Inconsistent
from full.normal_y import normalize
from low.native_bt import _copy
from . import diagonal_lift as dl
from . import strong_crown as crown
from .graded_trees import Outside, _need
from .three_digits import _l

Y_UNIT=(4,)
B_UNIT=(dc.HEAD,)
B_TWIN=((1,()),)*2
B_MARK=((2,()),)
Y_SEVEN=(7,)

def _block_list(t):
    """把 t 中的各个独立分量写为相对标准薄词，保留根。"""
    return tuple(gy.thin_power(oy.log_omega(oy.thin(u)))
                 for u in blocks.split_y(t,check=False))


def _payload(v):
    _need(v,"非空闭段才能作本档的正价")
    t=v[1:] if all(n==1 for n in v) else v
    return tuple(n for part in _block_list(t)for n in part)


def _inverse_payload(z):
    if not z:return (1,)
    _need(z[0]==1,"未见入口")
    cuts=[i for i,v in enumerate(z)if v==1]+[len(z)]
    terms=[]
    for i,j in zip(cuts,cuts[1:]):
        part=z[i:j]
        _need(gy.thin_standard(part),"附段不是相对标准的薄词")
        u=normalize(part)
        _need(not terms or terms[-1]>=u,"附段次序上升")
        terms.append(u)
    return blocks.add_y((1,),*terms,check=False)

@dataclass(frozen=True)
class Core:
    kind:str
    degree:int=0
    argument:tuple=()

    def write(self,bt):
        d=self.degree
        if self.kind=="floor":return B_UNIT if bt else Y_UNIT
        if self.kind=="bare":
            _need(type(d)is int and d>=3,"需要至少三行的全裸首段")
            return (dc.HEAD,((1,()),)*d) if bt else tuple(2**j for j in range(2,d+1))
        dl._level(d)
        if bt:
            k=_l(2,d-1)
            if self.kind=="pure":k=_l(2,d)
            elif self.kind in ("root","owner"):k+=(B_MARK+((int(self.kind=="owner"),()),),)
            elif self.kind=="closed":
                _need(self.argument,"闭附高为空")
                k+=tuple(c or B_MARK for c in _copy(self.argument,0,d+2))
            else:raise Outside("没有此种根部首段")
            return dc.HEAD,((1,k),)
        x=d+8
        if self.kind=="pure":
            r=comb(d+4,3)+3
            return (4,x,x+r,x+2*r,x+2*r+d+5)
        m=2*x-4
        if self.kind=="closed":
            return (4,x)+tuple(m-1+i for i in _payload(self.argument))
        _need(self.kind in ("root","owner"),"未识别末标记")
        return 4,x,m,m+2+int(self.kind=="owner")

    @classmethod
    def from_y(cls,h):
        if h==Y_UNIT:return cls("floor")
        _need(len(h)>=2 and h[0]==4 and h[1]>=8,"需要从 4,8 或更高处起始")
        x=h[1]
        if x==8:q=cls("bare",len(h)+1)
        else:
            d=x-8;m=2*x-4
            if h==cls("pure",d).write(False):return cls("pure",d)
            if h[2:]==(m,m+2):return cls("root",d)
            if h[2:]==(m,m+3):return cls("owner",d)
            q=cls("closed",d,_inverse_payload(tuple(i+1-m for i in h[2:])))
        _need(h==q.write(False),"没有还原出同一块")
        return q

    @classmethod
    def from_bt(cls,h):
        if h==B_UNIT:return cls("floor")
        _need(len(h)==2 and h[0]==dc.HEAD and bool(h[1]),"不是两列基本首段")
        c=h[1]
        if len(c)>1:
            q=cls("bare",len(c))
        else:
            p,z=c[0]
            _need(p==1 and z,"首槽的父号或费用不合")
            j=0
            while j<len(z)and z[j]==B_MARK*2:j+=1
            v=z[j:]
            if not v:q=cls("pure",j)
            elif v==(B_MARK+((0,()),),):q=cls("root",j+1)
            elif v==(B_MARK+((1,()),),):q=cls("owner",j+1)
            else:
                _need(v[0]==B_MARK,"附高含其它开名")
                ordinary=_copy(tuple(()if c==B_MARK else c for c in v),0,-3-j)
                _need(bt_standard(ordinary),"闭段材料不标准")
                q=cls("closed",j+1,ordinary)
        _need(q.write(True)==h,"基本首段未回读")
        return q


@dataclass(frozen=True)
class Label:
    levels:tuple[int,...]
    core:Core
    repeats:int=0

    def write(self,bt,*,check=True):
        _need(type(self.repeats)is int and self.repeats>=0,"同胞数为非负整数")
        base=self.core.write(bt)
        if self.levels and self.core.kind=="floor":
            raise Outside("裸头之前不能直接插正档")
        h=dl.raise_block(bt,self.levels,base,check=check)
        h+=( (B_TWIN,) if bt else Y_SEVEN )*self.repeats
        if check:dc.least(bt,h)
        return h

    @classmethod
    def parse(cls,h,bt,*,check=True):
        k=len(h)
        while k>1 and h[k-1]==(B_TWIN if bt else 7):k-=1
        ls,t=dl.lower_block(bt,h[:k],check=check)
        g=(Core.from_bt if bt else Core.from_y)(t)
        r=cls(ls,g,len(h)-k)
        _need(r.write(bt,check=check)==h,"最高层首段不在本族中")
        return r

def convert_heads(t,bt=False,*,check=True,resolver=None):
    """全双裸首段算法。只把无对应的单个首段交给可选的局部算法。"""
    side,to=("bt","y")if bt else("y","bt")
    readout=[]
    if check and not (bt_standard if bt else wy.standard)(t):raise Outside("输入非标准或达到上端")

    @lru_cache(maxsize=None)
    def rec(x):
        if not x:return ()
        y=ep.cnf(x,side)
        if not isinstance(y,ep.Atom):
            supp=set(ep.leaves(y))
            if any(v>=x for v in supp):raise Inconsistent("康托尔式未下降")
            return ep.restore_cnf(y,to,{v:rec(v) for v in supp})
        original=x if bt else crown.open_crown(x)
        def smaller(v):
            if v>=x:raise Inconsistent("相对首段在此项上没有严格降低")
            return rec(v)
        def transform(node):
            try:
                token=Label.parse(node.head,bt)
            except (ValueError,ArithmeticError):
                if not resolver:raise Outside("仍有一个未配对的高首段") from None
                target=resolver(node.head,bt,smaller)
                readout.append(('reference',(),0))
            else:
                g=token.core
                v=smaller(g.argument) if g.argument else ()
                target=Label(token.levels,Core(g.kind,g.degree,v),token.repeats).write(not bt)
                readout.append((g.kind,token.levels,g.degree))
            return dc.Node(target,tuple(transform(a)for a in node.children),smaller(node.exponent))
        tree=dc.shape(bt,original)
        other=dc.read(not bt,tuple(transform(n)for n in tree))
        return crown.crown(other) if bt else other
    ans=rec(t)
    if check:
        if not (wy.standard if bt else bt_standard)(ans):raise Inconsistent("目标未过原生标准检查")
        if convert_heads(ans,not bt,check=False,resolver=resolver)[0]!=t:
            raise Inconsistent("递归首段回读没有恢复原项")
    return ans,tuple(readout)


def predict(y,*,check=True):
    return convert_heads(tuple(y),False,check=check)[0]


def invert(b,*,check=True):
    return convert_heads(b,True,check=check)[0]

