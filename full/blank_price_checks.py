"""无先行标记的最小段及嵌套高度，真支往返测试。"""
from itertools import product
from multiprocessing import Pool
from . import third_relative as reader, weak_y
from .embedding import bt_standard
from low.native_bt import show_bt,bt_step,parse_bt

def extension(n,c,j):
    b=parse_bt("(0)(1^(2,1))(1,1,1)")
    for r in range(n):
        z=len(b);a=z+1
        h=(((a,()),(2,())),)*c
        if j==1:h+=(((a,()),),)
        if j==2:h+=(((a+c,()),),)
        if j==3:h+=(((a+c,()),(2,())),)
        if j==4:h+=(((a+c,(((a+c+1,()),(2,())),)),),)
        b+=(((2,()),(2,())),((z,h),))
    return b

def samples():
    for n,c,j in product(range(1,4),range(1,4),range(5)):
        b=extension(n,c,j)
        if not bt_standard(b):continue
        yield b
        for k in (1,2):
            child=bt_step(b,k)
            yield child
            for h in (0,1):
                yield bt_step(child,h)

def trial(b):
    key=reader._bt_key(b)
    if not bt_standard(b):raise AssertionError(show_bt(b))
    y=reader.from_BT(b)
    if not weak_y.standard(y) or key!=reader.y_key(y) or reader.to_BT(y,fast=False)!=b:
        raise AssertionError((show_bt(b),y))
    return y,key

def verify():
    tests=sorted(set(samples()))
    kold=yold=()
    with Pool(4)as p:
        for b,(y,k) in zip(tests,p.imap(trial,tests)):
            if y<=yold or k<=kold:
                raise AssertionError(("逆序",show_bt(b),y,yold))
            yold,kold=y,k
    print(f"核对 {len(tests)} 个不同标准项的整体次序及关闭捷径的双向回代")
if __name__ == "__main__":
    verify()
