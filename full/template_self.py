"""只把升层后原样自返的实头交给外部算法。假定输入为标准项。"""
from __future__ import annotations
from dataclasses import dataclass
from functools import lru_cache
from full import template_charge as ch, template_y_weak_epsilon as ep
from full import double_code as dc, strong as st, weak_y as wy
from full import template_promote as pb, template_promote_y as py
from full import embedding as emb
from low.native_bt import _copy
from experimental.strong_crown import crown, open_crown


def side(bt):return "bt" if bt else "y"
def epsilon(bt,i):return ep.epsilon(i,side(bt))


def _operate(bt):return pb.tw if bt else py.yy


@lru_cache(maxsize=32768)
def raw(bt,h):
    return pb.tw.code(((),)+h) if bt else py.yy.code(st.BASE+h,check=False)


@lru_cache(maxsize=32768)
def leaves(bt,h):
    return tuple(sorted({e for v in _operate(bt).names(raw(bt,h))
                           for e in ep.leaves(ep.cnf(v,side(bt)))}))


def rename(bt,h,table):
    if not table:return h
    ops=_operate(bt)
    g=raw(bt,h)
    vs={v:ep.restore_cnf(ep.cnf(v,side(bt)),side(bt),table)
        for v in set(ops.names(g))}
    return ops.build(ops.relabel(g,vs))[1 if bt else 2:]


def count(bt,h):
    """不进入完整弱区，BT 数实际保留槽，Y 数实际保留的数字。"""
    g=raw(bt,h)
    if not bt:return sum(isinstance(q,int)for q in g)-2
    def size(z):
        return sum(1+size(k) for c in z if not isinstance(c,pb.tw.Weak) for _,k in c)
    return size(g)


def last_bare(bt,h):
    if len(h)<2:return False
    if not bt:return list(py._events(st.BASE+h,3))[-1][-1]==3
    c=h[-1]
    while c[-1][1]:c=c[-1][1][-1]
    return c==((c[0][0],()),(1,()))


@lru_cache(maxsize=32768)
def stable(bt,h):
    """h 是已许可的双裸实头。零次终端不参加。"""
    if len(h)<2 or last_bare(bt,h):return False
    if not bt:return all(x>=8 for x in h[1:]) and py.level_word(st.BASE+h)
    if ((1,()),(1,())) in h[1:]:return False
    return not any(w.kids for w in pb.tw.names(pb.promote(h)))


@dataclass(frozen=True)
class Lift:
    word:tuple
    old:tuple
    high:tuple


@lru_cache(maxsize=32768)
def lift(bt,h):
    """直接输出上一层的全双裸词。低名和高名共用一份有限名次表。"""
    g,old,high=ch.code(side(bt),h)
    table={i:epsilon(bt,i) for i in range(len(old)+len(high))}
    z=ep.build(g,side(bt),table)
    word=dc.encode(True,z,check=False) if bt else py.encode(z,check=False)
    return Lift(word,old,high)


def unpack(bt,a):
    """以另一侧的真实名字表来逆解。"""
    z=dc.decode(bt,a.word,check=False)
    return ch.unpack(side(bt),z,a.old,a.high)


def unit(bt):
    return (pb.gt.HEAD,) if bt else (4,)


def walk(d):
    yield d.head
    for k in d.children:yield from walk(k)


def pieces(bt,u):
    return tuple(h for d in u.word for h in walk(dc.tree(bt,d)))


def atoms(bt,h):
    """本项全部直接自返实头，带相对的 ε 下标。"""
    if stable(bt,h):
        yield h
        return
    u=lift(bt,h)
    for f in u.high+pieces(bt,u):
        yield from atoms(bt,f)


def index(bt,e):
    return ch._finite_index(side(bt),e)


def map_cnf(v,bt,transfer):
    a=ep.cnf(v,side(bt))
    return ep.restore_cnf(a,side(not bt),{e:transfer(e) for e in set(ep.leaves(a))})


def map_word(w,bt,transform,transfer):
    def rec(a):
        return dc.Node(transform(a.head),tuple(rec(b)for b in a.children),
                       map_cnf(a.exponent,bt,transfer))
    return tuple(dc.pack(not bt,rec(dc.tree(bt,d))) for d in w)


class Missing(Exception):
    """留下的原子未提供跨侧配对。"""
    def __init__(self,bt,h):
        self.bt,self.head=bt,h
        super().__init__(bt,h)


class Translator:
    """resolve(bt,h) 仅在自返实头上调用。其 ε 叶使用自然数下标。"""
    def __init__(self,bt,resolve=None,*,check=True):
        self.bt=bool(bt)
        self.resolve=resolve
        self.check=check
        self.requests=[]

    def move_small(self,v):
        return epsilon(not self.bt,index(self.bt,v))

    @lru_cache(maxsize=32768)
    def head(self,h):
        bt=self.bt
        if stable(bt,h):
            self.requests.append(h)
            if self.resolve is None:raise Missing(bt,h)
            out=self.resolve(bt,h)
            if not stable(not bt,out):raise ValueError("给出的配对没有原样自返")
        else:
            a=lift(bt,h)
            f=tuple(map(self.head,a.high))
            if any(x>=y for x,y in zip(f,f[1:])):raise ValueError("高名次序未保持")
            w=map_word(a.word,bt,self.head,self.move_small)
            out=unpack(not bt,Lift(w,tuple(map(self.move_small,a.old)),f))
        if self.check:
            dc.least(not bt,out)
            if dc.tree(not bt,out).head!=out:raise ValueError("输出不是实头")
            if tuple(map(self.move_small,leaves(bt,h)))!=leaves(not bt,out):
                raise ValueError("支撑不符")
        return out

    def alphabet(self,h,change):
        bt=self.bt
        a=leaves(bt,h)
        z=rename(bt,h,{e:epsilon(bt,i) for i,e in enumerate(a)})
        return rename(not bt,self.head(z),{epsilon(not bt,i):change(e)
                                               for i,e in enumerate(a)})

    @lru_cache(maxsize=32768)
    def value(self,x):
        """输入为原生标准项。缺少的自返实头单独报出。"""
        bt=self.bt
        if not x:return ()
        a=ep.cnf(x,side(bt))
        if not isinstance(a,ep.Atom):return map_cnf(x,bt,self.value)
        t=x if bt else open_crown(x,check=self.check)
        w=dc.encode(bt,t,check=self.check)
        def lower(e):
            if e>=x:raise ValueError("普通叶没有下降")
            return self.value(e)
        r=map_word(w,bt,lambda h:self.alphabet(h,lower),lower)
        y=dc.decode(not bt,r,check=self.check)
        return crown(y,check=self.check) if bt else y


def witness(bt,y):
    """从任意非平凡标准单根 Y 词到无叶自返实头。两侧都只声称嵌入。"""
    if len(y)<2 or 1 in y[1:]:raise ValueError("须为非平凡的单根词")
    if bt:
        f=emb.embed(y)
        return (pb.gt.HEAD,)+_copy(f[1:],0,1)+(((1,()),)*3,)
    a=wy.encode(y)
    z=wy.encode(py.P,check=False)
    return wy.decode(z+tuple(z[-1]+tuple(wy.moved(q,0,2) for q in c) for c in a[1:]))[2:]
