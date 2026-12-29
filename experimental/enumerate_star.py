from .star import *
from . import mobile as prev
from low.native_bt import show_bt

def gen(y,i,maxv):
 yield y
 if i:
  for j in range(5,min(maxv,2*y[-1]+1)+1):
   u=y+(j,)
   if u>=Y1:break
   if not s.py.internal((1,2)+u):break
   if j==next(v for v in reversed(y)if v<j)+2:continue
   yield from gen(u,i-1,maxv)

def exhaust(depth=4,limit=48):
 count=0;past=()
 for h in gen(prev.Y1,depth,limit):
  if not s.stable(False,h):continue
  if dc.tree(False,h).head!=h or s.leaves(False,h):continue
  try:
   b=translate(h)
   assert past<b and translate(b,True)==h
  except Exception:
   print("FAIL",h,flush=True);raise
  past=b
  count+=1
  if count%10000==0:print("at",count,flush=True)
 return count


if __name__=='__main__':print(exhaust(4,44))
