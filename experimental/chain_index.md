# 对角点与相对转换的阅读索引

这组研究稿处理两个不同的问题。一是两端的一些初段序型能否精确相等，二是已知一对等秩起点时，能否从那里直接读取整个更高的区间。它们都没有自动给出全域算法。当前最重要的待核查处有三项。

1. **多组序数地址的反模型。** 见[对角汇总](chain_polynomial.md)和[反模型 §3](chain_modes.md)。从给定的单轴证明推广到多元序数地址时，需把前缀完成和任务图的全部手续在同一模型内实现。只接受单轴结论时，不要引用全部对角等式。
2. **自名局部表更换根材料。** 见[局部表 §3、6](chain_chi.md)。须在嵌套开闭交界处保留初始高价，且只在已封闭的弱区把再次出现的旧根算作可数支撑。后面的回填列结论以这个接口为假设。
3. **保留回填列的读图。** 最直接的版本是[显式回填列 §§3–4](chain_open.md)和[越过已有行时的支撑估计](chain_support.md)。前者须逐类核对嵌入是否仍保留带 \(\Omega\) 的类型，后者须核对分列移挂和背景比较。单次真支相符只是检验。

## 一、对角校准

用弱降自然数串 \(\Lambda=(d_1,\ldots,d_k)\) 表示 \(\sum_i\omega^{d_i}\)。记 \(A=T(\Lambda)\)、\(D=D_Y(\Lambda)\)。定义、真支关系及从 Y 到 BT 的单向不减秩嵌入见[对角上界](cnf_upper.md)。任意输入的分组下标由[同名程序](cnf_upper.py)计算。这项上界不需要先接受全部对角等式。

反方向的思路见[对角汇总](chain_polynomial.md)。末指数为正的极限可由两边真支之间的夹逼处理，核心是正串 \(P\) 后添 \(n\ge1\) 个零时的估计。BT 侧用[全额父链](last_price.md)、[前束复杂度](chain_classes.md)、[沿链传播](chain_execution.md)和[直接物理计算](chain_direct.md)。后者可以替代[原物理移植](chain_physical.md)的大部分接口。Y 侧用[有限地址反射](chain_fair.md)和[序数元组反模型](chain_modes.md)。\(P=(1)\) 时可直接使用用户给出的《有限嵌入链与三幂点》中的相应候选上界。特别是 \((1,3,9)\) 对应 \(\Lambda=(1,0)\)，此处的双向校准取决于上述单轴证明的有效性。它不是从两系统总序型相等直接推出的。

## 二、相对转换

前提为同一对角上 \(A,D\) 同秩，而且本次运行实际问到的更小参数有换算。对 \(\Lambda>\omega\)，由[静态入口 §1](chain_static.md)检验公共不动点条件。记 \(R=\operatorname{strong}(D)\)，\(M_0=(4,9,14,17,7)\)。以下简记
\[
       B=\Xi(A)[p,0][u^{[u+1,0]}],\quad
       S'=R\frown M_0\frown(6,11,16,18),\quad
       p=|A|,\ u=p+3,\ f=u+1 .
\]
\(S'\) 是原始词，输出时统一标准化。各层中间区间的算法是相对的，缺少实际参数时程序会抛出 Outside，不靠猜测完成反查。

|范围或思路|稿件|相应程序|
|---|---|---|
|普通幂、Veblen 及第一层树|[相对提升](chain_lift.md)、[两槽树](chain_tree.md)、[有限扩宽](chain_width.md)|[程序](chain_tree.py)、[核对](chain_checks.py)|
|静态行、整组、相对自名闭包|[静态](chain_static.md)、[整组](chain_groups.md)、[局部表](chain_chi.md)|[自名入口](chain_chi.py)、[核对](chain_chi_checks.py)|
|在整组后继续复写|[接合](chain_splice.md)、[有限行分列](chain_balance.md)|[接合](chain_splice.py)、[平衡](chain_balance.py)|
|\(B\) 与 \(S'\)，继而在 \(u\) 用第一行|[任意静态幂行](chain_charged.md)、[回填头](chain_reentry.md)|[幂行](chain_charged.py)、[回填头](chain_reentry.py)|
|扩大回填头可用的行|[有限行](chain_many.md)、[重复尾](chain_repeat_h.md)、[第一条 ω 行](chain_firstomega.md)、[穿越](chain_crossing.md)|[有限行](chain_many.py)、[穿越](chain_crossing.py)|
|\(B[f]\)、\(B[f,0]\)|[任意可数行](chain_independent.md)、[私有弱块](chain_payload.md)|[多份记号](chain_independent.py)、[私有弱块](chain_payload.py)|
|\(B[f,u,u]\) 与 \(S'\frown(15)\)|[显式回填列](chain_open.md)|[统一程序](chain_open.py)|
|允许回填列的用户越过所属点已有行|[支撑比较](chain_support.md)|[带上界的程序](chain_support.py)|

最后两稿用一个带有真实回填列的表统一前面的若干阶段。若只想试算一个较高例子，先读这两稿、[辅助秩](chain_balance.md)和[公用列映射](chain_charged.md)即可。以 \(\Lambda=(1,0)\) 为例，在包根运行

~~~python
from experimental.chain_open import Open, top
from low.native_bt import show_bt
b,y=top((1,0))
c=Open()
print(show_bt(b),y)
assert c.to_BT(y)==b and c.from_BT(b)==y
~~~

逐支运行 python3 -B -m experimental.chain_open 及 python3 -B -m experimental.chain_support。后者的界是开端点，反查使用已检查能覆盖目标的真实 BT 上界。这里检验的语法、真支、标准性和程序往返都不代替上述三个数学假设的证明。
