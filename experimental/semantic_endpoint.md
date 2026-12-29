# 只求端点等式时，可以完全绕开应答程序的计算化

这是[最高组压缩稿](axis_cut.md)第 4 节的另一条证明组织。它把等式的依赖缩到两项数学改写。这条路无须运行证明搜索、选择可计算的解码器族、构造有限正边世界或验证新的递归程序。真正需要互译算法时，这一点也限制了它的用途。

记 \(d\ge1\)，\(A_j=T(\omega^d j)\)，\(j=1,2,\dots\)。这里右边的指数串恰为 \(j\) 个 \(d\)，并非单个 \(dj\)。目标为
\[
 \rho_Y(1,d+3)=\rho_B(T(\omega^{d+1})).
\]
沿用上游原本的全真数论、全域填充关系、原始的非有效应答命题及公正序比较。两个需核对的输入分别是

* **输入甲。** 用[标准包版本](standard_rows.md)的模型，物理维数为 \(d\)，用[签发路径](issue_paths.md)和[固定最高组](axis_cut.md)的时钟。对每个 \(A_j\)，3211 的限制序 \(P_j\) 在每个这样的标准包模型上满足域内归纳。
* **输入乙。** 辅助结构中引入一枚排名行及每个外部自然数各一枚递归行，用 \(d\) 个序数坐标。若它满足[标准包稿 §§2–5](standard_rows.md)的全体有限语法公理，则能构造甲所需的一个模型及 RankTransfer.Placement。在 SecondCase 分支中若直接得到原完整模型，只用甲在完整模型上的相应结论。

这里不能假设 Axiom.arithmetic 的真数论是可判定的。以下证明是纯数学的蕴涵。

## 1. 固定一个声明序

在原始 3211 的第 \(d\) 层选择一套 Decoder、全模型认证及最终保护程序，不对随 \(d\) 的选择提出计算要求。它们的标准数域已经是良序。令 \(P_j\) 在其域内只保留正的历史号，并要求投影词满足[最高组稿 §1](axis_cut.md) 的内部数值测试，取 \(m=j-1\)。式中的每个项和有界量词均有 Raw.PR 或 Raw.PRPred 证明，故有一个对全部数模型都正确的无搜索测试号。取这样一个程序，得限制域。比较程序沿用原来的，域内良序性由限制得到，因而可取为上游的 Declared.Order。

每个 \(x\le A_j\) 在标准数上都有正历史号。任取一号即给从该闭段到 \(P_j\) 的严格保序嵌入。特别地
\[
                    \rho_B(A_j)< P_j.\mathrm{otp}
                                   \le P_j.\mathrm{full.otp}.       \tag{1}
\]
不要求这些码可计算地选出。第二个不等式只是把域外点放到最前面的原有填充。

## 2. 有限签名就能反驳负目标

用 [WO-PTO-Lean 固定版本](https://github.com/Phyrion1343/WO-PTO-Lean/tree/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap) 的原始
\(\texttt{Aux.target}(P_j.\mathrm{full})\)。假如每个长 \(d\) 的有限签名都没有驳斥树，则特别地，取乙所述签名的任一个有限初段都有含负目标的模型，由原来的 AuxComplete.complete。由一阶紧致性，所有有限语法公理加负目标在同一个可数三类模型中成立。把法律中的数、序数等号取商正规化。任何固定公式与它需要的公理，均在某个有限初段里。故正规化后的共同模型满足乙的前提，包括原版的真算术句。

取乙给出的 Placement。按甲得到在被安置的头部数域上的域内归纳。用 [Declared.induction](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/Declared.lean)、Readback.minima 和 [Placement.lift](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/RankTransfer.lean) 得到辅助结构上填充公式的归纳。这里直接用 Placement.lift，故不要求该模型满足所有原版供应。由 [AuxArithmetic.agreement 与 challenge](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/AuxArithmetic.lean)，这正是 \(P_j.\mathrm{full}\) 的目标归纳，矛盾。agreement 要用的那条真数论句在这个证明里原样保留。

因此有某个有限签名出现驳斥树。它有多少行在这里无关紧要。按[未经改写的 Aux.compiles](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/CompCompiler.lean)，取得键长 \(d\) 的 Challenge.Realizes。直接用[原来的 Challenge.program](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/Challenge.lean)，得到
\[
                  P_j.\mathrm{full.otp}
                     < b(d+1)=\rho_Y(1,d+3).                       \tag{2}
\]
这里 \(b(k)\) 按 Native.root_values 就是 \((1,k+2)\) 的秩。整个第 2 节没有把任何一个数学上的存在命题当作可以执行的算法。

## 3. 夹逼

由 (1)、(2) 对每个外部 \(j\) 有严格号，取上确界得
\(\rho_B(T(\omega^{d+1}))\le \rho_Y(1,d+3)\)，共尾性见[最高组稿 §4](axis_cut.md)。另一个不等号是[点态对角上界](cnf_upper.md)的直接推论。两输入成立时即得等式。\(d=0\) 的端点另由低段处理。

**结果范围。** 即便对[计算化证明](reverse_compiler.md)或[直接 MAX 构造](max_fair.md)仍有疑虑，它们也没有出现在这里的两项输入之中。当前最大的独立核对工作是甲、乙这两项跨源码改写，尤其是有限外块的名字商以及对同一个模型的有限段扩充。在它们完全核定以前，这一族端点保持条件形式。
