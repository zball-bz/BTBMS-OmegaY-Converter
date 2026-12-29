"""统一单高标读法。独立从两套原生树取样，检查反查与分支位置。"""
from __future__ import annotations
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from random import Random
from time import monotonic
import argparse
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from evidence.replay import inputs
from experimental import single_jump as sj,ladder
from full import embedding as emb, weak_y as wy
from full.fan import size,cover
from low.native_bt import _prefix,bt_step,show_bt

def sample_b(seed=50263,paths=100,depth=15,maxlen=34):
    seen=set()
    rng=Random(seed)
    for i in range(paths):
        b=sj.B_TOP
        for d in range(depth):
            n=rng.randrange(2,8) if d==0 else rng.choice([0,1,1,2,2,3])
            b=bt_step(b,n)
            m=size(b)
            if m>maxlen or rng.random()<.17:
                b=_prefix(b,rng.randint(min(m,4),min(m,maxlen)))
            if b<=ladder.B_TOP:break
            if b in seen:continue
            seen.add(b)
            yield b

def sample_y(seed=31927,paths=100,depth=20,maxlen=21):
    seen=set()
    rng=Random(seed)
    for i in range(paths):
        y=sj.Y_TOP
        for d in range(depth):
            n=rng.randrange(2,9) if d==0 else rng.choice([0,1,1,2,2,3])
            y=wy.step(y,n)
            if len(y)>maxlen or rng.random()<.24:
                y=y[:rng.randint(min(len(y),5),min(len(y),maxlen))]
            if rng.random()<.46 and y[-1]>1:
                y=y[:-1]+(rng.choice([y[-1]-1,rng.randint(1,y[-1])]),)
            if y<=ladder.Y_TOP:break
            if y in seen:continue
            seen.add(y)
            yield y

def work(p):
    tag,words,through,stride=p
    c=Counter()
    errors=[]
    pairs=[]
    def report(kind,v,e=None):
        c[kind]+=1
        if len(errors)<5:
            errors.append((kind,v if tag!='bt' else show_bt(v),str(e)[:240]))
    for k,v in enumerate(words):
        try:
            if tag=='bt':
                b=v
                y=sj.invert_digits(b,budget=12000)
            else:
                y=v
                b=sj.predict(y)
            if not wy.standard(y) or not emb.bt_standard(b):
                report('domain',v)
                continue
            if tag=='corpus':
                if b!=ladder.predict(y,check=False):
                    report('disagree',v)
            if tag=='bt' or stride and k%stride==0:
                if not (sj.predict(y,check=False)==b if tag=='bt' else sj.invert_digits(b,budget=12000)==y):
                    report('inverse',v)
                    continue
                c['roundtrip']+=1
            c['words']+=1
            pairs.append((y,b))
            if y and y[-1]>1 and through>0:
                j=None
                previous=None
                parent=_prefix(b,size(b)-1)
                for n in range(through+1):
                    child=sj.predict(wy.step(y,n))
                    if not child<b or previous is not None and child<=previous:
                        report('branch_order',v,(n,show_bt(child)))
                    if j is None and parent<=child:
                        j=n
                    h=cover(b,child)[0]
                    if n==0 and h>size(b)+2:report('h',v,h)
                    if n>=3:
                        if h<n-1:report('H',v,(n,h,show_bt(child)))
                        c['branch_tests']+=1
                    previous=child
                c[f'j={j}']+=1
        except Exception as ex:
            report('error',v,repr(ex))
    return pairs,c,errors
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('tag',choices=['corpus','bt','y'])
    parser.add_argument('--paths',type=int,default=120)
    parser.add_argument('--through',type=int,default=0)
    parser.add_argument('--stride',type=int,default=0)
    parser.add_argument('--jobs',type=int,default=1)
    opt=parser.parse_args()
    t=monotonic()
    gen=inputs() if opt.tag=='corpus' else (sample_y if opt.tag=='y' else sample_b)(paths=opt.paths)
    data=sorted(set(gen))
    print('总数',len(data),flush=True)
    c=Counter()
    prior=None
    tasks=((opt.tag,data[j:j+32],opt.through,opt.stride) for j in range(0,len(data),32))

    logged=0
    with ProcessPoolExecutor(max_workers=opt.jobs) as pool:
        for j,(pairs,stats,errors) in enumerate(pool.map(work,tasks)):
            c+=stats
            if errors and logged<20:
                print(*errors,flush=True)
                logged+=len(errors)
            for y,b in pairs:
                if prior is not None and not (prior[0]<y and prior[1]<b):
                    if c['order']<5:print('order',prior[0],show_bt(prior[1]),y,show_bt(b),flush=True)
                    c['order']+=1
                prior=y,b
            if j%12==11:
                print('核对',j*32+32,c,round(monotonic()-t),flush=True)
    print('汇总',c,round(monotonic()-t),flush=True)
    if any(c[z]for z in ['domain','disagree','inverse','branch_order','h','H','error','order']):
        raise SystemExit(1)
if __name__=='__main__':main()
