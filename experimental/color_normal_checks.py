"""随机有序表上的整片改写回放。"""
from collections import Counter
from random import Random
from . import color_normal as cn
from low import static_norm as n
def arbitrary(count=100,seed=334,maxwidth=10,maxheight=5):
 rng=Random(seed)
 for _ in range(count):
  A=((),(n.ONE*rng.randrange(2,maxheight+1),))
  m=rng.randrange(3,maxwidth+1)
  for i in range(m-2):
   c=(n.ZERO,)*len(A)
   possible=[]
   while True:
    c=n.up(A,c)
    if n.top(c)>n.ONE*maxheight:break
    if (n.top(c)==n.ONE and n.winner(c)[0]==0 or c[-1] and n.top(A[-1])==n.ONE):continue
    possible.append(c)
   if not possible:break
   c=rng.choice(possible)
   A+=(c,)
   if n.top(c)==n.ONE:
    for k in range(rng.randrange(3)):A+=(A[-1]+(n.ZERO,),)
  yield A


def trial(count=25000):
    out=Counter()
    for a in arbitrary(count,maxwidth=14):
        cn.normalize(n.parents(a),verify=True,
                     rename={k:2*k+1 for k in range(1,80)},stats=out)
    return out


if __name__=='__main__':print(trial())
