# 直接构造原像时怎样处理非标准 ω-Y 词

有时从 BT 写出一个有相同展开秩的 ω-Y 词，比一开始要求这个词标准更容易。最后只须把它替换为 ω-Y 的唯一等秩标准代表。这一步不会改变跨系统证明的义务。原始词必须先有独立的等秩依据。

[normal_y.py](normal_y.py) 用 Python 标准库实现无提取弱岩浆 ω-Y 的保秩标准化。只要是首项为 1 的正整数词或空词都能作为数学输入。这是一个单系统算法。所依据的标准化定理和改写规则来自 Phyrion1343 的[标准化工程](https://github.com/Phyrion1343/1Y-OmegaY-Normalization-Lean/tree/main/omega-y/normalization)，这里将投影部分改成原生数值的单调搜索。未把 Python 实现与外部 Lean 程序的等价性当作已有形式化结论。

## 1. 挑选控制

令 \(A\) 为[祖先表](weak_y.py)，\(v\) 为输入数列。从第二列 \(m=1\) 起，取
\[
             a=\max\{j<m:A_m|j=A_j\}, \qquad w=m-a.
\]
这就是将该位数值升一后的坏根和宽度。若实际的 \(i>m\) 列比从 \(i-w\) 按 \(a\mapsto m\) 搬来的预期严格小，则在此重新挑选控制。相等就沿用。首个严格较大的 \(x\) 就是最早失败。再在此前的所有 \(m\) 中保留确实一直匹配到 \(x-1\) 且在 \(x\) 失败的，选最短周期。没有失败就返回当前数列。依据见[返回判据](https://github.com/Phyrion1343/1Y-OmegaY-Normalization-Lean/blob/main/omega-y/normalization/returns.md)和[单次扫描](https://github.com/Phyrion1343/1Y-OmegaY-Normalization-Lean/blob/main/omega-y/normalization/executable.md)。

## 2. 把地址的向上取整改写为整数二分

零强度时按独立兄弟规则删除预报中多写的几份。其余令
\[
   d=\lfloor(x-a-1)/w\rfloor,\quad z=a+dw,\quad f=x-dw.
\]
\(C(i)\) 表示在原前缀 \(v_{<f}\) 之后用整数 \(i\) 读成的末列。令 \(S\) 表示[精确搬移](https://github.com/Phyrion1343/1Y-OmegaY-Normalization-Lean/blob/main/omega-y/normalization/copy.md) \(a\mapsto z\)，中间空隙用实际接缝列取小。按逆列序二分搜索
\[
             i_*=\min\{i:S(C(i))\ge A_x\}.
\]
固定前缀的合法末列按数值连续编号，\(S\) 严格保序。首差在某个旧端点 \(j\ge a\) 时，移后的最右首差在像端点。首差早于 \(a\) 时，插入段因 \(a\) 处分量相同而相同。故判据单调。最小值存在可用[投影存在性](https://github.com/Phyrion1343/1Y-OmegaY-Normalization-Lean/blob/main/omega-y/normalization/projection.md)；也可将 \(f-1\) 处要求提高到其任意充分高的顶层自由地址，搬后最后分量已超过 \(A_x\)。\(v_f\) 未过界，故从 \(v_f+1\) 开始倍增即可。

于是新的短列为 \(U=C(i_*)\)，所需的开闭区间左端恰好是 \(S(C(i_*-1))\)。在当前 \(x\) 位置把输入数值减一后若正好等于该左端，就到了最小长列。算法从未将非像地址里的多个列号无条件合为一个。

## 3. 保留和分列

用最小长列测试、底树是否还有续列，并按[分列选择第七节](https://github.com/Phyrion1343/1Y-OmegaY-Normalization-Lean/blob/main/omega-y/normalization/rewrite.md)计算三个可能的末界。在一根 \(p\) 的强度门槛 \(s\) 上，末界取最后一棵强度严格大于 \(s\) 的**直接孩子**的整棵底子树末端。即使这棵树在孩子之后又有多个分支，末界仍以同一个孩子为准。分列后通常取移入的旧末列前驱的数值紧后继，唯有原坏根等于 \(p\)、原峰不超过 \(s\)、峰的末次数为零且在其行根还有越过末界的强引用时，改用饱和双列。随后使用[受保护的末孩子](https://github.com/Phyrion1343/1Y-OmegaY-Normalization-Lean/blob/main/omega-y/normalization/spacer.md)。

每一步重新核对改写后的表确实由其数值读回，并且在 \(f\) 位严格增加。保持秩及整轮停机是上述带保护、最短周期策略的结论，证明见[改写与宽度界](https://github.com/Phyrion1343/1Y-OmegaY-Normalization-Lean/blob/main/omega-y/normalization/overview.md)。严格增加本身不保证停机。实现直接列出会使用的有限地址，极大跳跃或很长的中间词可能消耗很多内存和时间。

## 4. 两种快捷改写

上面给出的是 normalize 中指定 shortcuts=False 的保底路径。默认先执行有预算的快捷路径，做法见[上游说明第七节](https://github.com/Phyrion1343/1Y-OmegaY-Normalization-Lean/blob/main/omega-y/normalization/executable.md)。每次执行前仍然先判当前表是否标准。若非标准，尝试以下规则。

1. 用末列的付款根 \(m\) 测试末端是否为一整份虚拟副本。宽 \(w=x-m\)，查 \(a=m-w\) 是否为第 \(m\) 列升一后的坏根，核对中间各列和最后升一列的移像完全相符。成功就收回为截至 \(m\) 的升一前缀。
2. 否则从右向左检查较晚的控制列，要求第一处失配是超标，且从短侧落点的升一前缀可到达这个控制前缀的升一式。这个条件用第 1 节的扫描从指定列开始检验，最后一次须在控制列上重新取得严格余量，或起点已经是控制列。若未找到有效的晚控制，仍用原失败处。快捷阶段在此使用无保护的保秩改写。

初始预算为 \(2048+64|v|\)，每次快捷改写减一。耗尽后使用前述带保护的策略直至自然停止。总步数无上限。快捷改写只需要保秩，长期终止仍由后一个策略给出。两条路所得标准代表由唯一性相同。例如 \(1,4,5,8,18,26,21,31,40,69\) 分别花 3 步与 7 步到达 \(1,4,5,9\)。保底路径第一次还要补入受保护末孩子。

## 5. 使用

在本包根目录运行

~~~bash
python3 -B convert.py normalize-y '1,2,5,7,10,5'
python3 -B convert.py normalize-y '1,3,10,38' --json
~~~

结果分别是 \(1,3,4,2,5,7,10,5\) 和 \(1,4\)。后者另有[对角双向公式](../experimental/seed_spectrum.md)。Python 中传入记录函数可以重看每个投影落点、保留起点及额外分列。

~~~python
from full.normal_y import normalize
history = []
result = normalize((1, 2, 5, 8, 10), trace=history.append)
assert result == (1, 3, 4, 2, 5, 8, 10)
assert all(step.cut >= 1 for step in history)
~~~

