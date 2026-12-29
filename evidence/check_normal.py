"""交叉验证 ω-Y 标准化或闭高度的反向直接构造。"""

from __future__ import annotations

import argparse
import itertools
import json
import random
import subprocess
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from time import monotonic

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from evidence.replay import inputs
from experimental.reverse_closed import ENDPOINT,compile_bt
from full import weak_y as wy
from full.normal_y import normalize
from low import bridge as b


def raw_words():
    yield ()
    yield (1,)
    for k in range(1, 6):
        for w in itertools.product(range(1, 9),repeat=k):
            yield (1,)+w
    r=random.Random(8395342)
    for _ in range(11_000):
        k=r.randint(2,12)
        bound=r.choice([8,10,14,22,40,100,150,400])
        yield (1,)+tuple(r.randint(1,bound) for i in range(k))


def external(path, words):
    # 把整数写成字符串，以免 JS 的浮点数破坏很大的数字。
    driver="""const solve = require(process.argv[1]).create({path:false});
const rows = JSON.parse(require('fs').readFileSync(0, 'utf8'));
console.log(JSON.stringify(rows.map(row=>solve.normalize(row).output)));"""
    source=[b.show_y(w) for w in words]
    out=subprocess.run(['node','-e',driver,str(path)],input=json.dumps(source),capture_output=True,text=True)
    if out.returncode:
        raise RuntimeError(out.stderr[:600])
    data=json.loads(out.stdout)
    if len(data)!=len(words):raise RuntimeError("外部结果数目不符")
    return list(map(b.parse_y,data))


def check(params):
    words,reverse,ref=params
    count=Counter()
    raw=[]
    results=[]
    for index,y in enumerate(words):
        if reverse:
            B=b.to_BT(y)
            r=compile_bt(B)
            if y!=r:count['编译后还需标准化']+=1
        else:
            r=y
        def record(x):
            count['改写']+=1
            if x.split:count['分列']+=1
            if x.spacer:count['加一末孩子']+=1
        z=normalize(r,trace=record)
        if not wy.standard(z) or z<r or (reverse and z!=y):
            raise AssertionError((index,y,r,z))
        if z!=r:count['非标准原词']+=1
        count['输入']+=1
        raw.append(r)
        results.append(z)
    if ref is not None:
        expected=external(ref,raw)
        for w,v,t in zip(raw,results,expected):
            if v!=t:raise AssertionError((w,v,t))
        count['与上游标准代表相同']+=len(words)
    return count


def run():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--normal-js",type=Path,help="上游 normal.js，需 Node.js。仅运行可信的本地源码。")
    parser.add_argument("--reverse",action="store_true",help="用语料中不超过 U 的词，运行独立的 BT 逆编译")
    parser.add_argument("--jobs",type=int,default=1)
    parser.add_argument("--limit",type=int)
    opts=parser.parse_args()
    ref=opts.normal_js.resolve(strict=True) if opts.normal_js else None
    it= (y for y in inputs() if y<=ENDPOINT) if opts.reverse else raw_words()
    words=list(itertools.islice(it,opts.limit))
    print("输入数",len(words),flush=True)
    chunks=((words[j:j+120],opts.reverse,ref) for j in range(0,len(words),120))
    t=monotonic()
    total=Counter()
    with ProcessPoolExecutor(max_workers=opts.jobs) as pool:
        for i,c in enumerate(pool.map(check,chunks)):
            total+=c
            if i%24==23:print(dict(total),"秒",round(monotonic()-t),flush=True)
    print("合计",dict(total),"秒",round(monotonic()-t))


if __name__=="__main__":
    run()

