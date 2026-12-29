"""J_d 及裸槽表两方向独立的标准性、语法和次序检验。"""

from __future__ import annotations
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from itertools import islice
import argparse

from experimental import column_words, mixed_parents
from full import palette
from full.embedding import bt_standard
from full.normal_y import normalize
from full.ordinal_y import thin
from full.weak_y import standard
from low.native_bt import show_bt
from low.static_norm import normalize as norm


def entries(x,p,n,d,one):
    for j in range(p+1):
        for k in range(d+1):
            e=(j,2*k-1 if k else 0)
            yield (e,)
            if n>1:
                for z in entries(x,j,n-1,d,one):
                    if e<z[0] or one and z[0][0]!=j:continue
                    yield (e,)+z


def tables(length,degree,slots,total,same=False):
    def visit(prefix,room):
        if len(prefix)>length or not room:return
        for c in entries(len(prefix),len(prefix)-1,min(slots,room),degree,same):
            t=prefix+(c,)
            if palette.standard(t):
                yield palette.decode(t)
                yield from visit(t,room-len(c))
    yield from visit(((),),total)


def worker(args):
    batch,same,also=args
    program=column_words if same else mixed_parents
    cases=Counter()
    out=[]
    for b in batch:
        if not bt_standard(b):raise AssertionError(("非原生表",show_bt(b)))
        u=program.raw(b)
        y=normalize(u)
        if not standard(y):raise AssertionError(("非标准 Y",show_bt(b),y))
        t=program.predict(y,check=False)
        if t!=b:raise AssertionError(("回读",show_bt(b),y,show_bt(t)))
        if also:
            emitted=norm(program.read_raw(u))
            if emitted!=palette.columns(palette.encode(b)):
                raise AssertionError(("原始回读",show_bt(b),u))
            if not same and all(len({p for p,h in c})<=1 for c in b):
                if column_words.raw(b)!=u or column_words.predict(y,check=False)!=b:
                    raise AssertionError(("两个读法",show_bt(b)))
                cases["same_check"]+=1
        cases["all"]+=1
        if any(len({p for p,h in c})>1 for c in b):
            cases["different_parents"]+=1
        if thin(y)!=u:cases["changed"]+=1
        out.append((b,y))
    return cases,out


def run(length=3,degree=2,slots=2,total=6,same=False,also=False,jobs=1):
    if min(length,slots,total,jobs)<1 or degree<0:raise ValueError("范围有误")
    stream=tables(length,degree,slots,total,same)
    def batches():
        while batch:=list(islice(stream,48)):yield batch,same,also
    c=Counter()
    last_b=last_y=()
    with ProcessPoolExecutor(jobs)as pool:
        for counts,out in pool.map(worker,batches()):
            c+=counts
            for b,y in out:
                if not(last_b<b and last_y<y):
                    raise AssertionError(("顺序",show_bt(last_b),last_y,show_bt(b),y))
                last_b,last_y=b,y
    return dict(c)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--length",type=int,default=3,help="非根列上限")
    p.add_argument("--degree",type=int,default=2,help="最大正次数")
    p.add_argument("--slots",type=int,default=2,help="一列最多几笔")
    p.add_argument("--total",type=int,default=6,help="全表外槽总数上限")
    p.add_argument("--same",action="store_true",help="只取每列同父的表")
    p.add_argument("--also",action="store_true",help="也复查原始词，并在适合时使用同父算法核对")
    p.add_argument("--jobs",type=int,default=1)
    print(run(**vars(p.parse_args())))
