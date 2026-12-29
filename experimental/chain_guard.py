"""论文中有限准入条件的直接核验器。保持实际父号和每个附高的真实栈。
输入原始零基 BT 森林。无需序比较证明搜索。见 chain_direct.md。"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import combinations_with_replacement
from random import Random

from .cnf_upper import bt_diagonal
from low.native_bt import bt_step


def _rel(f,x,old=None):
    """内部名取相对位置。外名按原号或共同账本重标。"""
    def label(p):
        if p>=x:return (1,p-x)
        return (0,p if old is None else old[p])
    return tuple(tuple((label(p),_rel(h,x,old)) for p,h in c) for c in f)


def _rise(w,h):
    i=len(w)
    while i and w[i-1]<h:i-=1
    return w[:i]+(h,)



@dataclass(eq=False)
class Node:
    line:tuple
    pos:int
    stack:tuple

    def __post_init__(self):
        self.x=len(self.stack)
        self.col=self.line[self.pos]
        self.stop=self.pos+1
        while self.stop<len(self.line):
            c=self.line[self.stop]
            if not c or c[0][0]<self.x:break
            self.stop+=1
        self.higher=self.line[self.pos+1:self.stop]
        self.up=self.stack[self.col[0][0]] if self.col else None
        self.steps=[]
        w=()
        for p,h in self.col:
            w=_rise(w,_rel(h,self.x))
            self.steps.append(w)
        self.final=w
        self.first=self.scan(((),))
        self.paid=self.key(self.first)
        self.out=self.next(self.first)
        self.anc=[]
        t=self.up
        while t is not None:
            self.anc.append(t)
            t=t.up
        self.history=[]
        t=self.out
        while t is not None:
            self.history.append(t)
            t=t.out
        self.complete=self.key(0)

    def scan(self,w):
        return next((k for k,h in enumerate(self.steps) if h>w),len(self.col))

    def next(self,cursor):
        return self.stack[self.col[cursor][0]] if cursor<len(self.col) else None

    def tail(self,cursor):
        return (self.col[cursor:],)+self.higher

    def key(self,cursor,old=None):
        return _rel(self.tail(cursor),self.x,old)


def _rows(f,stack=()):
    """检查底父树的前序、兄弟次序、首裸约束，并保留全部高内位置。"""
    start=len(stack)
    outer=not start
    path=[]
    prev={}
    for i,c in enumerate(f):
        x=len(stack)
        assert all(0<=p<x for p,h in c)
        assert all(a>=b for a,b in zip(c,c[1:]))
        if not outer:
            assert c and c[0][0]>=start-1
        v=Node(f,i,stack)
        root=not c if outer else c[0][0]==start-1
        if root:path=[]
        else:
            assert v.up in path
            path=path[:path.index(v.up)+1]
        path.append(v)
        if v.up in prev:
            left=prev[v.up]
            assert left.stop==i
            assert v.complete<=left.complete
        prev[v.up]=v
        assert (v.first==1)==bool(c and not c[0][1])
        assert v.first<=1
        stack=stack+(v,)
        yield v
        for _,h in c:
            delta=((x,()),(x,()))
            j=0
            while j<len(h) and h[j]==delta:j+=1
            tail=h[j:]
            for z in tail:
                if z[0][0]==x:
                    assert z[0]==(x,()) and (len(z)==1 or z[1][0]<x)
                else:assert z[0][0]>x+j
            yield from _rows(h,stack)


def _validate(v):
    assert set(v.history)<=set(v.anc)
    names={u.x:u.x for u in v.history}
    assert v.key(v.first,names)==v.paid
    if v.out is None:
        assert all(v.paid<z.paid for z in v.anc if z.out is None)
    for k,w in enumerate(v.steps):
        y=v.next(k)
        dest=v.next(k+1)
        t=v.key(k+1)
        while y is not dest:
            assert y is not None and y in v.anc
            assert dest is None or dest.x<y.x
            j=y.scan(w)
            assert t<y.key(j)
            y=y.next(j)
    return len(v.steps)


def check(f, exps, r):
    """在下降史呈示以外的纯有限测试。不给另一个标准化算法作判定。"""
    assert exps and exps[0]>0 and all(a>=b>=0 for a,b in zip(exps,exps[1:]))
    pure=((((1,0),()),((1,0),())),)
    cap=tuple(pure*d for d in exps)
    nodes=0
    cost=0
    for v in _rows(f):
        assert v.final<=cap
        v.full_depth=1+v.stack[v.col[-1][0]].full_depth if v.final==cap else 0
        assert v.full_depth<=r
        cost+=_validate(v)
        nodes+=1
    return nodes,cost


def test(loops=6,seed=908):
    rng=Random(seed)
    seen=set()
    total=nodes=slots=0
    for l in range(1,5):
        for seq in combinations_with_replacement(range(4),l):
            if not seq[-1]:continue
            seq=seq[::-1]
            for j in range(loops):
                r=1+j%6
                f=bt_diagonal(seq,r+1)
                for _ in range(18):
                    if not f or len(repr(f))>1450:break
                    n,k=check(f,seq,r)
                    total+=1
                    nodes+=n
                    slots+=k
                    seen.add(f)
                    f=bt_step(f,rng.choices(range(4),weights=(4,5,3,1))[0])
    print("核验项",total,"不同项",len(seen),"物理位置",nodes,"槽",slots)

if __name__=="__main__":test()
