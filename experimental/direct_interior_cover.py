"""嵌在早记录内的幂次降表检查。"""
from random import Random
from collections import Counter
from full.embedding import bt_standard
from low.native_bt import bt_step
from .direct_switch_cover import State,PARAM,exponents
from .direct_interior import which
from .direct_interior_checks import inputs,nodes


def test(size=1000,d=3,m=5,steps=16,seed=42225):
    rng=Random(seed);st=Counter()
    for a in inputs(rng,size,d,m):
        b=a.bt()
        for x in list(nodes(a.rows))[1:]:
            low=b+(((x,()),),)
            if not bt_standard(low):continue
            turn=b+(((x,()),(0,())),)
            v=which(turn,True,check=False)
            assert v
            t=rng.choice(PARAM)
            p=v.bp(exponents(t),check=False)
            if not bt_standard(p):continue
            trial=State.start(v,t)
            plan=[]
            for _ in range(steps):
                if len(trial.y)>50 or len(trial.b)>85 or max(trial.y)>5000000:break
                j=rng.choice((0,0,1,1,2))
                if len(trial.y)>22:j=min(j,1)
                plan.append(j)
                try:
                    w=trial.reveal()
                    q=w.step(j)
                except Exception:
                    print(v,t,plan,trial,flush=True);raise
                if q is None:break
                assert q.b<trial.b
                st['steps']+=1
                if w.alias():st['alias']+=1
                st['released']+=int(w.alias()>q.alias())
                trial=q
            st['cases']+=1
            st['depth']=max(st['depth'],len(v.path))
    print(dict(st))


if __name__=='__main__':
    import sys
    test(*map(int,sys.argv[1:]))
