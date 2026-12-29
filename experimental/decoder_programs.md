# 一致产生 3211 证明需要的两个数值程序

这里补上[有限证明搜索](auxiliary_input.md)第 1 节保留的输入参数。\(n\) 是外部自然数，\(M_n=(0)(1^{\Delta^{n+1}})\)。以下均指 [3211 源码中的 Proof 目录](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/tree/main/Proof)。每个文件名省略扩展名。为避免误解，本文给出纸面的程序生成法，未提供将 Lean 证明转为代码的软件。

**结论。** 可一致算出无搜索程序 \(d_n,r_n\)，同时满足下列两点。

1. 在标准自然数上，\(d_n(i,i)\) 表示 \(\texttt{read n (check n) i}\) 成功，\(r_n(i,j)\) 按读出的词排序，同词按号码排序。
2. 对每个 \(\texttt{Thin.Model true (n+1)}\)，其数部对于这对程序有 \(\texttt{AllModels}\) 要求的线序性及域内归纳。

证明用原始数值程序的构造和 3211 的模型定理。无需从序数相等、良基性或任意形式的经典存在定理中提取自然数见证。

## 1. 编码和两种编译

程序是有穷树，叶子取零、后继、左投影、右投影，结点取配对、复合、原始递归。见 [R5KProgramCompiler.Built](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5KProgramCompiler.lean)。二元输入以所用源码的自然数配对表示。程序树转测试号用同一枚举的 \(\texttt{indexOf}\)。

**标准计算。** 当接口仅要求在标准数上给出某个原始递归函数时，可用任一具体原始递归表达式。将普通列表操作按配对、解配对、定长迭代展开。如须对子树递归，则按数码从小到大列表制表，每个真子表达式已出现。源程序中有关编码的详细递推见 [R5WCodeBase](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WCodeBase.lean)、R5WCodeTree、R5WCodeRows、R5WCodeLocal。对布尔测试输出 1 或 0。标准模型上这些有限构造的算值证明，正给出 \(\texttt{Built}\) 或 \(\texttt{BitTest}\) 所需的等式。

**模型内部计算。** 后续保护与验史要求对所有数模型都符合给定公式。按 [RawPR](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/ACA/RawPR.lean) 和 [RawCode](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/ACA/RawCode.lean) 直接编译。每步保留程序树。对项，规格为每个模型的运行图等于所给函数。对谓词，规格为输出 1 当且仅当该模型中公式成立。

|语法操作|程序树或操作|
|---|---|
|代入 \(f(g(x))\)、配对|分别为 \(\mathrm{comp}(f,g)\)、\(\mathrm{pair}(f,g)\)|
|固定测试号 \(c\) 作用于 \(u,v\)|\(\mathrm{comp}(c,\mathrm{pair}(u,v))\)，其中 \(c\) 是该号的无搜索程序|
|等于、小于、否定、合取|Raw.eq、Raw.lt、Raw.neg、Raw.con|
|\(\forall i<t(x)\ P(x,i)\)|\(\mathrm{comp}(\mathrm{Raw.allBound}(P),\mathrm{pair}(\mathrm{id},t))\)|
|\(\exists i<t(x)\ P(x,i)\)|同式换为 Raw.exBound|
|\(\texttt{of_iff}\)、改名、展开定义|保留原树|
|变成 \(\texttt{BitTest}\)|对已有的谓词树 \(c\) 使用 Raw.bit \(c\)|

其余联结词按上述定义展开。条件项按 R5WPoolAddress.choose_pr 编译，不能用元语言询问模型。最后一行使用 [R5KProgramGuardBase.uniformTest](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5KProgramGuardBase.lean)。该证明中存在量词所包的程序恰是 \(\texttt{Raw.bit c}\)。后面的函数名和正确性证明不会改变语法。

有两个需要特别处理的地方。

* R5WInternalArray.compute 将一个给定**标准**函数的某个无搜索实现解释到每个数模型中。对固定的各处调用，先按标准计算选取程序树，再用这棵树在模型中的唯一运行值定义该处的函数。相同的函数名在所有调用处共用同一实现。原来的 \(\texttt{compute_pr}\) 和 \(\texttt{compute_std}\) 的证明对任一这样的实现成立。随 \(n\) 变化的 R5WHistoryWalk.frame 用 \(\texttt{snapshot n}\) 的显式算法，先解出路径，再计算给定长度的初段及剩余路径。它的递推见该文件的 \(\texttt{snapshot_pr}\)。若希望保留源文件中其余所有 \(\texttt{compute}\) 名字的选择，也可把那些与 \(n\) 无关的有限多个无搜索程序固定一次。这里使用的 \(\texttt{frame}\) 可单独定义，后续仅用 \(\texttt{frame_pr}\) 和由普通计算得到的 \(\texttt{frame_std}\)。这样不要求一个任意的经典选择算子随 \(n\) 可计算。
* R5WBlocksRead.Scan.countFn、R5WPoolAddress.levels、R5WCrossSizeTable.loop 对已经有模型内规格的基例和递推程序再取 \(\mathrm{prec}\)。直接用刚编出的两个程序。若原定义在这里选择了另一对内部规格相同的树，则结果在每个模型内也相同。理由是固定参数后，两棵递归树的运行值相等是允许的数谓词，运行图可定义。用该模型的数归纳，零处由基例，后继处由归纳假设和递推程序在**所有内部数**上的相等得到。不能只验证两个递推在标准数上算值相等。

这一区分也解释了为何可以改写最初的标准计算，却不能事后任取一个标准等价的程序代替整个验史。

## 2. 具体程序生成顺序

把四元组写成 \(D=(o,h,a,c)\)，编号依次是投影、历史准入、验词、词的比较。记 \(\mathcal{B}(P)\) 为第 1 节模型内编译后取位，二元测试按配对代入。对一元式默认忽略第二输入。令
\[
 G(A,C)(s)= A(s,s)\ \land\
 \mathop{\forall x,y,z\le s}_{A(x,x),A(y,y),A(z,z)}
 \Big[\neg C(x,x)\land(C(x,y)\land C(y,z)\to C(x,z))
       \land(\neg C(x,y)\land\neg C(y,x)\to x=y)\Big].
\]
下标表示只在三点均通过 \(A\) 时要求方括号内公式。这是 R5KProgramGuardBase.Checks，其程序为 \(\mathcal B(G(A,C))\)。下文出现的等式给出待编译的模型内公式。

**第一步。** 按标准计算编译
\[
  D_0=(\texttt{physical n},\texttt{carrier n (check n)},
       \texttt{allowed n},\texttt{precedes}),\qquad
  t=\texttt{good n}.
\]
见 [R5WCodeProject.decoder](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WCodeProject.lean)、R5WInternalLocal.test。\(o\) 返回读出词的编码，失败时返回空词编码。令 \(a_0,h_0\) 为两个初始测试。该步允许任选实现，后文固定相同的树。

**第二步。** 设
\[
  a_1=\mathcal B\big(a_0(x,x)\land\texttt{Audit}(D_0,t,x)\big),\qquad
  a=\mathcal B\big(G(a_1,c)\big),\qquad B=(o,h_0,a,c).
\]
Audit 按 R5WInternalLocal.audit_pr 编译。由 [R5WInternalSeal.refineDecoder](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WInternalSeal.lean)，\(B\) 通过 Certified 及 Linear。

**第三步。** 尾项必须包含发送者检验。取
\[
 Q=(\texttt{R5WReselectSend.check}\ B)\land \texttt{R5WSiblings.unitCheck}(n),\qquad
 F=\texttt{R5WJoin.checks}\ B\ (\texttt{R5WCrossJoin.query}\ B\ Q).
\]
这行给出了逐项展开检查的入口，包括两个跨层检查、字母检查、各带及同胞检查。传入的 \(Q\) 不能简化成单独的真命题。令
\[
  h=\mathcal B\big(h_0(i,i)\land(i\ne0\to\texttt{Checked}(B,F,i))\big),\qquad
  D=(o,h,a,c).
\]
Checked 是 [R5WHistorySeal.checked_pr](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WHistorySeal.lean) 的式子。它要求投影和路径本身相符，并在每个正步端点检查 \(F\)。这里的 \(\texttt{Extra.and}\) 只接合两个检查的程序及证明。

为核对这一步，可沿 [R5WCrossJoinJoint.joint](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WCrossJoinJoint.lean) 一直读至 R5WSiblingsBook.joint_tight。沿途把外层检查作为额外合取项传下去，最后在 R5WHistorySeal.tighten **只加强一次**历史程序。回程证明以同一个 \(o,a,c\) 导出新解码器的 verify。也可直接看出，Trace 只读 \(o,a,c\)，\(F\) 的各检查对解码器读的是同一比较程序，新的历史号没有出现在它们的定义中。这里免除了程序自指。于是 \(D\) 仍满足 Certified、Linear，且有 \(\texttt{R5WCrossJoin.verify}\ D\ Q\)。

**第四步。** 令 \(v_i\) 表示在输入 \(i\) 上运行 \(o\) 的值。形成
\[
\begin{aligned}
 d_0(i)&=h(i,i)\land(i=0\lor a(v_i,v_i)),\\
 r(i,j)&=i\ne0\land\big(j=0\lor c(v_i,v_j)
       \lor(v_i=v_j\land i<j)\big).
\end{aligned}
\]
对 \(d_0,r\) 用 \(\mathcal B\) 取得两棵程序树，继续对前者加保护。最后输出
\[
                  d=\mathcal B(G(\mathcal B(d_0),\mathcal B(r))),\qquad r_n=\mathcal B(r),\qquad d_n=d.
\]
这就是 R5WCodeProject.Decoder.link 以及 R5WCodeGuard.Programs.protect 的实际构造。每处 \(\mathcal B\) 复用同一套编译，内部出现的程序可直接复制。

## 3. 为什么对层数一致，为什么同时对全部模型正确

以上描述以固定文件中的有限公式为宏。它们的数值层级参数有三种用法，均可机械展开。

* 普通算术和列表计算中把 \(n\) 当常数。例如从空词起重复 \(n+1\) 次添一列，得到 R5WCodeLocal.pr_capWord 的程序。由此编出第一步的验行、验词、验史、读回和位置平移后的验行。
* 模型内部需要堆入 \(n+1\) 层时，从零程序起逐次接 R5WInternalLocal.cap_pr 的后继式。R5WHistoryWalk.origin 只是再接有限次配对和后继。有限个外部位置的检查逐一接合，例如 [R5WLetterRowsCheck.fits_pr](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WLetterRowsCheck.lean) 是从 \(j=0\) 到 \(j=n\) 的有限析取，字面常数 \(j\) 用 \(j\) 个后继。R5WSmallLettersTest.witness_pr 同理。
* 关于内部位置、码、路径、重排的量词按模型内有界量词编译。特别是这些量词的上界可能是非标准数，故第 1 节的外层编码必须保留模型内的迭代。测试内部若调用某个已固定的程序，则把它的语法树接入复合项。检查的递归入口就是上文给出的检查式与其相应的 \(\texttt{pr}\) 组成项，不展开关于标准正确性、价格或执行的证明。后者可能涉及不可计算的选择，但不出现在检查程序中。

因此只需对一个固定的有限表达式语法作代入，以及按给定的外部自然数作有限递归。第 1 节的规格对组成树归纳保持。其核心是把每个 \(\texttt{Raw.PR}\) 或 \(\texttt{Raw.PRPred}\) 的构造当作「程序树及其证明」的二元组，使用上文所列明的第一分量。这里没有假设从任意 \(\texttt{Prop}\) 取第一分量的有效方法。

最后核对调用的模型定理确实足够一般。[R5WReselectReviewBody.safe_iff_send](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WReselectReviewBody.lean) 适用于任意通过三项条件的 \(D,t,Q\)。由第三步已有三项，且 \(D.c=B.c\)。把 [R5WReselectSend.sendProof](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WReselectSend.lean) 中的 \(B,D\) 取为上述二者，余项取 unitCheck，即得所需 SendAt。故 \(D\) 满足 \(\texttt{SafeWords}(n+1)\)。[R5WCodeCofinal.Decoder.models](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WCodeCofinal.lean) 直接给出第四步两棵程序所需的全部模型结论。标准数上的断言由相同的链接、保护和各检查的标准有效性得到。

于是原始两个程序可以由 \(n\) 确定。此结论只解决证明搜索的输入。它与把一棵有限证明变成实时下降标号的工作相互独立。
