"""自返实头的第一个四行区间。见 self_front.md。"""
from __future__ import annotations
from functools import lru_cache
from full import template_self as s, template_pair_rows as rows
from full import template_promote_y as py, template_graft as tg, graft_y as gy
from full import template_support as ts, double_code as dc
from low.native_bt import _copy


def bare(*p):
    return tuple((i,())for i in p)


B0=rows.B_THREE
Y0=rows.Y_THREE
B1=B0+(bare(1,1,1),bare(3,3))
Y1=Y0+(8,13)


def start(bt):return B0 if bt else Y0
def border(bt):return B1 if bt else Y1


def _take_y(part):
    body,v=gy.unweak(part)
    j=1
    kin=[]
    while j<len(body) and body[j]==12:
        i=j
        j=py._stop(body,j+1,12)
        kin.append(_take_y(tuple(x-4 for x in body[i:j])))
    children=[]
    while j<len(body):
        if body[j]!=11:raise ValueError("8 点以下只能有 12、11 和末弱区")
        i=j
        j=py._stop(body,j+1,11)
        children.append(py.lower(tuple(x-4 for x in body[i:j])))
    return tuple(kin),tuple(children),v


def _take_bt(part):
    if part[0]!=bare(0,0,0):raise ValueError("须为三裸子块")
    v=()
    if tg.LOW in part:_,part,v=tg.peel(part)
    children=[]
    kin=[]
    while len(part)>1:
        e=tg.previous(part)
        if not e:raise ValueError("须为多裸子树")
        if len(e[0])==3:kin.append(_take_bt(e))
        elif len(e[0])==2 and not kin:children.append(e)
        else:raise ValueError("三裸、双裸的次序错误或宽度出界")
        part=part[:-len(e)]
    return tuple(reversed(kin)),tuple(reversed(children)),v


def unpack(bt,h):
    if h[:len(start(bt))]!=start(bt):raise ValueError("不在指定首段")
    if bt:
        t=((),)+_copy(h[1:],1,-1)
        return tuple(_take_bt(q)for q in ts.blocks(t)[1:])
    out=[]
    j=len(Y0)
    while j<len(h):
        if h[j]!=8:raise ValueError("须以 8 开头")
        i=j
        j=py._stop(h,j+1,8)
        out.append(_take_y(h[i:j]))
    return tuple(out)


def _put_bt(group):
    kin,children,v=group
    z=(bare(0,0,0),)
    for g in kin:z=tg.wide_star(z,_put_bt(g))
    for e in children:z=tg.wide_star(z,e)
    return tg.wide_weak(z,v)if v else z


def _put_y(group):
    kin,children,v=group
    z=(8,)
    for g in kin:z+=tuple(t+4 for t in _put_y(g))
    for e in children:z+=tuple(t+4 for t in py.rise(e))
    return gy.weak(z,v)if v else z


def build(bt,groups):
    if bt:
        r=((),bare(0,0,0,0))
        for g in groups:r=ts.place(r,_put_bt(g))
        return (tg.HEAD,)+_copy(r[1:],0,1)
    return Y0+tuple(v for g in groups for v in _put_y(g))


def side(bt):return s.side(bt)


def terminal(bt,d):
    """('m',) 末差二，('v',V) 以普通弱区结尾，() 其它。"""
    op=s._operate(bt)
    g=s.raw(bt,d)
    if bt:
        z=g[-1]
        while not isinstance(z,op.Weak) and z[-1][1]:
            z=z[-1][1][-1]
        if isinstance(z,op.Weak):return ('v',z.name)
        if z==bare(z[0][0],0):return ('m',)
    else:
        if isinstance(g[-1],op.Weak):return ('v',g[-1].name)
        if d==(4,)or list(py._events((1,2)+d,3))[-1][-1]==2:return ('m',)
    return ()


class Front(s.Translator):
    """输入分解由上层递归负责。仅接纳规定初段内的实头。"""
    def __init__(self,bt,*,check=True):
        super().__init__(bt,self.resolve,check=check)

    def resolve(self,bt,h):
        if h<start(bt):
            return rows.translate_letter(h,side(bt),self.move_small,three=True)
        if h==border(bt):return border(not bt)
        if h>border(bt):raise s.Missing(bt,h)
        def change(z):
            kin,children,v=z
            if self.check and any(e>=h for e in children):
                raise ValueError("材料没有严格下降")
            return (tuple(map(change,kin)),s.map_word(children,bt,self.head,self.move_small),
                    s.map_cnf(v,bt,self.move_small))
        out=build(not bt,tuple(map(change,unpack(bt,h))))
        if self.check and not start(not bt)<=out<border(not bt):
            raise ValueError("换侧后超出自返区间")
        return out

    @lru_cache(maxsize=32768)
    def head(self,h):
        if h>border(self.bt):raise s.Missing(self.bt,h)
        y=super().head(h)
        if self.check:
            u=terminal(self.bt,h)
            if u and u[0]=='v':
                u=('v',s.map_cnf(u[1],self.bt,self.move_small))
            if terminal(not self.bt,y)!=u:
                raise ArithmeticError("末位类型未保持")
        return y

    def letter(self,d,change=None):
        """单个许可双裸字母。change 在原 ε 叶上给出跨侧对应。"""
        if change is None:change=self.move_small
        if d>border(self.bt):raise s.Missing(self.bt,d)
        return s.map_word((d,),self.bt,lambda h:self.alphabet(h,change),change)[0]


@lru_cache(maxsize=4)
def get(bt,check=True):
    return Front(bt,check=check)


def translate(d,bt=False,change=None,*,check=True):
    return get(bt,check).letter(d,change)


def star_border(bt):
    return tg.star(rows.B_THETA,B1)if bt else gy.star(rows.Y_THETA,Y1)


def right(d,bt=False,change=None,*,check=True):
    """D⋆e_1⋯⋆e_k[v]，各 e_j 小于开上端。"""
    f=get(bt,check)
    if change is None:change=f.move_small
    p=rows.B_THETA if bt else rows.Y_THETA
    q=rows.Y_THETA if bt else rows.B_THETA
    def head(h):return q if h==p else f.alphabet(h,change)
    if not p<=d<=star_border(bt):raise ValueError("超出 D 后指定字母段")
    return s.map_word((d,),bt,head,change)[0]
