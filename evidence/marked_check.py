"""按真实 BT 分支和紧凑原子前缀测试含老子树的普通行。"""

from __future__ import annotations

import argparse
import random
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import monotonic

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from experimental import ladder, reverse_open
from full import marked as m
from full.normal_y import normalize
from full.ordinal_y import exp_omega, log_omega
from full.fan import size
from low.native_bt import _prefix,bt_step,show_bt


def cases(seed=901,paths=600,maxwidth=22):
    r=random.Random(seed)
    seen=set()
    for _ in range(paths):
        t=m.TOP
        for j in range(32):
            if not t:break
            if t not in seen:
                seen.add(t)
                yield t
            full=m.as_bt(t)
            n=r.choice([0,1,1,2,2,3])
            next_form=m.step(t,n)
            native=bt_step(full,n)
            if native!=m.as_bt(next_form):
                raise AssertionError(("分块与实际步骤不同",t,n))
            if len(next_form)>maxwidth or len(native)>maxwidth or j>0 and r.random()<.25:
                low=min(size(native),size(m.B0))
                high=min(size(native),2*maxwidth)
                limit=r.randint(low,high)
                next_form=m._cut(next_form,limit)
                if _prefix(native,limit)!=m.as_bt(next_form):
                    raise AssertionError("安全截断不同")
            t=next_form

def verify(params):
    forms,stride,compare=params
    c=Counter()
    for j,t in enumerate(forms):
        try:
            full=m.as_bt(t)
            if not m.base.native_bt.reachable(m.BT_TOP,full):
                raise ValueError("BT 可达检验失败")
            v=m.as_shadow(t,verify=True)
            normal=normalize(v)
            c["分块"]+=1
            if any(isinstance(e,m.Block) for e in t):c["封闭块"]+=1
            if sum(isinstance(e,m.Entry) and e.marked for e in t)>1:c["多处标记"]+=1
            if compare:
                # 这个反向编译器与分块算法没有相互调用。
                trial=normalize(reverse_open.compile_bt(full,check=False))
                if exp_omega(trial)!=normal:raise ValueError(("另一编译器的指数不符",trial,v,normal))
                if ladder.predict(trial,check=False)!=full:raise ValueError(("正向投影不符",trial))
                c["另一路"]+=1
            if stride and j%stride==0:
                actual=log_omega(v)
                if ladder.predict(actual,check=False)!=full:raise ValueError(("取对数后不符",actual))
                if m.to_BT(actual)!=full:raise ValueError(("正向回代",actual))
                if m.from_BT(full)!=actual:raise ValueError(("逆向重建",actual))
                c["双向回代"]+=1
        except Exception as ex:
            raise RuntimeError((str(ex)[:450],str(t)[:500],show_bt(m.as_bt(t)))) from ex
    return c


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--jobs",type=int,default=1)
    p.add_argument("--paths",type=int,default=20)
    p.add_argument("--roundtrip",type=int,default=32)
    p.add_argument("--compare",action="store_true")
    opt=p.parse_args()
    t=monotonic()
    all_forms=list(cases(paths=opt.paths))
    print("表数",len(all_forms),flush=True)
    total=Counter()
    chunks=((all_forms[i:i+32],opt.roundtrip,opt.compare)for i in range(0,len(all_forms),32))
    with ProcessPoolExecutor(max_workers=opt.jobs) as pool:
        for i,c in enumerate(pool.map(verify,chunks)):
            total+=c
            if i%20==19:print(dict(total),round(monotonic()-t),flush=True)
    print("合计",dict(total),round(monotonic()-t),flush=True)


if __name__=="__main__":
    main()
