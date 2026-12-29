"""从严格下降历史的 ω-Y 标记构造保序嵌入。只负责有限串和插入算法。

任一初段都需要调用者提供能处理所有允许历史的标记规则。此处未实现
逻辑证明编译。保序嵌入通常有空隙，不能直接作为等秩转换。
"""

from __future__ import annotations

from bisect import bisect_left
from dataclasses import dataclass
from functools import lru_cache
from typing import Callable

from . import weak_y as wy

Word = tuple[int,...]
Stack = tuple[Word,...]


def fits(word:Word, d:int) -> bool:
    return wy.standard(word) and (len(word)<2 or word[1] <= d+2)


@lru_cache(maxsize=512)
def _one(y:Word,d:int,check:bool) -> Word:
    if check and not fits(y,d):
        raise ValueError("下标不满足维数或标准性")
    table=[()]
    head=(wy.extend((),0,d+1),)
    for c in wy.encode(y,check=False):
        table.append(head+tuple(wy.moved(h,0,1) for h in c))
    return wy.decode(table,check=check)


def wrap(exponents: Stack, d: int, *, check=True) -> Word:
    """把弱降的一列有界维标准词写成一个高一维的标准词。"""
    if type(d) is not int or d < 0:
        raise ValueError("维数须为非负整数")
    if any(x < y for x, y in zip(exponents, exponents[1:])):
        raise ValueError("下标串必须弱降")
    return tuple(i for y in exponents for i in _one(y, d, check))


def unwrap(word:Word,d:int) -> Stack:
    """已知维数时的有限像判定，返回原下标串。"""
    word=tuple(word)
    cuts=[i for i,v in enumerate(word) if v==1]+[len(word)]
    out=[]
    for start,end in zip(cuts,cuts[1:]):
        saved=wy.encode(word[start:end])
        block=[]
        for c in saved[1:]:
            if c[0]!=wy.extend((),0,d+1):
                raise ValueError("缺少公共高根")
            if any(h and h[0][1]==0 for h in c[1:]):
                raise ValueError("旧的块根被写入块内下标")
            block.append(tuple(wy.moved(h,0,-1) for h in c[1:]))
        out.append(wy.decode(block))
    exps=tuple(out)
    if wrap(exps,d)!=word:
        raise ValueError("不是封装的像")
    return exps


def probe_below(upper: Stack, trial: Word, d: int) -> Stack | None:
    """求 upper 以前一枚仍覆盖 trial 的下标串，无则返回 None。"""
    if not upper:
        return None
    x=upper[-1]
    prefix=upper[:-1]
    if wrap(prefix,d)>=trial:
        return prefix
    if not x:return None
    def attempt(n):
        if x[-1]==1:
            return prefix+(x[:-1],)*n
        return prefix+(wy.step(x,n),)
    lo,hi=0,1
    while wrap(attempt(hi),d)<trial:
        if hi>len(trial):return None
        lo,hi=hi,min(hi*2,len(trial)+1)
    while hi>lo+1:
        mid=(hi+lo)//2
        if wrap(attempt(mid),d)>=trial:
            hi=mid
        else:lo=mid
    return attempt(hi)


def insert_word(floor:Stack,r:Word,copies:int) -> Stack:
    if copies<1:
        raise ValueError("至少保留一份")
    i=len(floor)
    while i and floor[i-1]<r:
        i-=1
    return floor[:i]+(r,)*copies


@dataclass
class Entry:
    point:object
    trail:tuple
    value:Stack
    code:Word
    floor:Stack


class Recorder:
    """有最大元、最小元及可算后继的一层。顺序由调用者选定的固定日程决定。"""
    def __init__(self, d:int, top, first, successor:Callable, label:Callable):
        self.d=d
        self.first=first
        self.successor=successor
        self.label=label
        key=self._key((top,))
        stack=(key,)
        self.entries=[Entry(top,(top,),stack,wrap(stack,d),())]

    def _key(self,trail):
        k=tuple(self.label(trail))
        if not fits(k,self.d):
            raise ValueError("降列标记不是本维数内的标准词")
        return k+(1,)

    def add(self,point) -> Word:
        if point<self.first or point>self.entries[-1].point:
            raise ValueError("点不在当前层内")
        i=bisect_left(self.entries,point,key=lambda e:e.point)
        old=self.entries[i]
        if old.point==point:
            return old.code
        trail=old.trail+(point,)
        r=self._key(trail)
        if r>=old.value[-1]:
            raise ValueError("历史延长以后标记没有严格下降")
        value=insert_word(old.floor,r,len(self.entries)+1)
        if not old.floor<value<old.value:
            raise ArithmeticError("越过保留区间")
        code=wrap(value,self.d)
        self.entries.insert(i,Entry(point,trail,value,code,old.floor))
        old.floor=value
        return code

    def reserve(self,trial:Word):
        """安排一次最小覆盖查询，并固定后续插入区域。须放在约定的日程内。"""
        trial=tuple(trial)
        if not wy.standard(trial):
            raise ValueError("查询词不是标准词")
        i=bisect_left(self.entries,trial,key=lambda e:e.code)
        if i==len(self.entries):
            raise ValueError("当前层上界太小")
        right=self.entries[i]
        if right.code==trial:
            return right.point
        p=probe_below(right.value,trial,self.d)
        if p is None:
            return right.point
        right.floor=max(right.floor,p)
        return self.first if i==0 else self.successor(self.entries[i-1].point)

