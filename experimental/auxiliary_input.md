# 反向下降标号的输入可以只用有限一阶证明

这是[有限带标号](fair_labels.md)的上游步骤。以下区分三个问题。

* 将每个实际 BT 词找回 3211 证明使用的程序码。
* 从声明域的模型结论得到一份可以枚举查找的有限辅助证明。
* 从这份证明取得可执行的、逐步降低有限带端点的应答程序。

前两项可以与第三项分开。本篇主要处理第二项，解释怎样避免调用「所有真算术句」的判定器。第三项还有独立的构造义务。使用的 WO-PTO 参考位置均来自[固定版本](https://github.com/Phyrion1343/WO-PTO-Lean/tree/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap)。

## 1. 声明域上真正需要的比较

对固定 \(n\)，用 [3211 的 Decoder.covers](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WCodeCofinal.lean)。它给出的两个数值测试记为 \(d,r\)。令
\[
             P(y,x)=d(y,y)\land d(x,x)\land r(y,x).
\]
若声明域为全域则相应的 \(d\) 取真。对实际标准 BT 表 \(a\le M_n\)，按 [R5WCodeSearch 的 seek](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WCodeSearch.lean) 从小到大找首个能读回它的号即可，不取序数最小元。存在性来自 \(\texttt{Decoder.covers}\) 及 \(\texttt{seek_closed}\)。程序的通用输入是编码后的原表达式。\(\texttt{read}\) 是有限检验。对 \(b<a\)，读出的两个不同词在 \(r\) 下严格同向，故每个真实下降都给出 \(P\) 的下降。

这里原来的测试程序是参数，不能先把它换成任意另一套在标准自然数上碰巧同意的比较程序。证明所用的模型中可能有非标准自然数。特别是 [R5WCodeProject.Decoder.link](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WCodeProject.lean) 和[数值保护](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5KProgramGuardBase.lean)要求同一份投影与保护程序在每个 \(\texttt{RawModel}\) 中满足内部公式。给定这份声明域的两个程序，下面的证明搜索对程序码一致。[程序生成稿](decoder_programs.md)按原有的有限程序构造给出一致的 \((n,d,r)\) 生成过程。

## 2. 直接使用整个域内比较式

[AuxTransfer.Interprets.valid](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/AuxTransfer.lean) 为比较序型，把声明域外的点按自然序放在域以前，并把整个关系编成一枚其他程序号。这里不必这样做。只把目标改成对 \(P\) 的整域归纳。

确实，对不在域中的任一 \(x\)，没有 \(P\) 前驱。任一进展集自动包含它。在域内，进展条件恰为原有的域内进展条件。用[同一解释](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/SetTreeInterpret.lean)把域内归纳传回。其数字部分保真地搬运 \(d,r\) 两个原测试，并保留数域中的允许集合，所以交、代入及上述分域论证完全相同。也可以先在解释后的数域用带域外点的公式作归纳，因为 \(P\) 蕴含该式，随后直接在元语言中对允许的集合作进展比较。**不调用** [AuxArithmetic.agreement](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/AuxArithmetic.lean) 将新比较认作另一枚程序号的真算术句。

这里还需保留的算术仅供数模型使用。[AuxBase.Good.base](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/AuxBase.lean) 中的 \(\texttt{truth}\) 只对 \(\texttt{paBase}\) 的公理调用。把 \(\texttt{Aux.Axiom.arithmetic}\) 的前提缩为 \(\texttt{paBase}\) 后，这一步仍然原样成立。数集归纳来自 \(\texttt{natInd}\)，全理解来自扩充的理解公理。构造集合树所用的正是 \(\texttt{Good.arithmetic}\)，即这两项和 \(\texttt{paBase}\)。其余辅助世界和查询公理分别来自解释本身的序数归纳、有界性及递归模式，不再使用数域的全真理。原始论证中的模型存在性仍可用经典数学，不作为求值器的动态数据。


## 3. 一阶枚举

输入为第 1 节的两个程序以及所用的外层维数 \(i=n+1\)。令 \(K=i+1\)。事实上可以固定 \(r=2,m=1\)。[Exact.comparison_unconditional](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/Exact.lean) 给出所需的过程、基本性及提升性，[Comparison](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/Comparison.lean) 把取得的签名具体取为两行、每类一个参数。数值替换不改变这两个数字。从小到大交错枚举有限递归签名 \(S\) 及 [Refute](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/AuxProof.lean) 的有限树。要求递归签名的自由变量、前符号及清洁性限制按 [AuxTheory](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/AuxTheory.lean) 检查。根待驳是假号的 \(P\) 归纳公理。唯一改动是数论公理只取 [RawPA](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/ACA/RawPA.lean) 中的 \(\texttt{paBase}\)。它由可判定的[程序等式](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/ACA/RawSyntax.lean)模式和一条配对算术句组成。其余均为有限语法检查。闭合规则的符号原子一致性只涉及有限项。从一开始也可使用通常的一阶证明树和原子冲突规则。

[SetTreeInterpret.interpret](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/SetTreeInterpret.lean) 中的时间表只用于证明至少有一个合用签名。按第 2 节削弱后仍有这样的签名。对任一标准化后的辅助模型，应用同一构造取得原理论模型和数域置入。由 [RankTransfer.back](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/RankTransfer.lean) 在辅助模型的允许集合上得到对**公式** \(\texttt{Declared.padded}\) 的归纳。它包含 \(P\) 的每一个有序对，所以 \(P\) 的任一进展集也对这个填充关系进展。故 \(P\) 归纳成立。由同一[一阶完备性](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/AuxComplete.lean)，前述枚举终于会成功。不必计算术语的整个模型、选取某个非标准数，或找出哪个签名最小。

## 4. 数值原子的处理

优先使用[核对稿第 5 节](finite_audit.md)的逐程序公式。以下保留另一种写法。

即使找到了这棵树，若对任意程序号直接用「在标准自然数上输出 1」作可判定测试，仍然错误。[Enumeration.standard](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/ACA/Enumeration.lean) 明确允许半判定程序。可进一步使用纯算术版本的有限树。

把数论基础取为带零、后继、原始递归函数及其图的 Peano 算术定义扩张。也可用纯关系语言，每个函数给出唯一存在公理和递归等式。每条固定图的检验可计算，唯一存在公理可用函数值给证。将程序号 \(t\) 的测试统一换成
\[
                         \exists s\; V_t(x,y,s).
\]
这里 \(s\) 是一个有限求值树，输入为 \(\operatorname{pair}(x,y)\)，要求输出为 1，\(V_t\) 用原始递归检验。适当改名防止捕获。以这种语法重新作第 3 节的证明搜索，不在运行时逐次判定原测试。

说明它何以足够。把一个扩充模型的原测试关系解释为上述存在式。零、后继和投影的图显然正确。配对和复合的两方向，分别用有限见证树的拆接给出。原始递归在 0 用基例，在后继处多接一个已编码的递归结果和一次递推函数求值。用数归纳得到无搜索程序的全性。搜索指令要求此前各次检验都有非停步结果并于指定步首次取中，拆接对应有限序列即可。对两个求值树的高度做数归纳给出函数性。配对取规定的算术配对，故还满足配对算术句。这些都是 Peano 算术中的有限编码推理。所需的扩充公式归纳由理解和数集归纳提供。于是还原得到第 3 节的模型。程序测试的替换仅引入受缚的数变量，不增加序数键长，不产生新的递归符号，所有递归体也一同替换。因此扩充版本也有有限证明。

在外部应答的最后一步，只在实际给出 \(P(y,x)\) 的正例时需要它的真见证。三个有限计算证书可直接运行至给证为止。没有必要对任意输入判定该存在式的否定。

## 5. 与编译器的接口

找到证明不等于运行证明。采用[逐程序公式](finite_audit.md)时，可以直接将所求比较编成一枚可判定原子，避免在[取前驱命令](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/CompDescend.lean)中打开计算见证。其余全体半可判定测试可以只用逻辑构造和可判定原子表示。反证法和后继选择的计算解释另见[程序契约](realized_contracts.md)和[指令](continuation_rules.md)。
