# 同一切口的所有签发可以同时计算

本篇给出另一种降维，不用[标准包方案](standard_rows.md)改变模型定义。它精简的是 [3211 的执行时钟](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/tree/main/Proof)。所有名称均指该目录中对应的 Lean 文件。核心是本次切口对签发的依赖具有特殊形式，只需要检查旧对象编码的有限路径。由此原来单独留给签发次序的一整个序数坐标可换成三个有限相位。

改动的直接调用位置列在[引用定位](source_sites.md)。下文先证明局部替换的精确性，再说明把它接回原论证需要的接口。结论是纸面上的降维推导，不是上游原证明已经形式化的结论。

## 1. 使签发条件成为合取

固定一个外域、旧头部 \(H\)、当前切口 \(e\)、全部外部参数和所有较早切口的位表。旧序数域记作 \(O\)。本段用的「有限」均包括模型内的非标准自然数长度。按 [R5WRegisterRule](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WRegisterRule.lean) 记

* \(B\) 为 \(\texttt{base}(W,e)\)。它只读较早切口的合并位，第一个切口直接使用原表。
* \(I(x)=\texttt{initial}(W,e,x)\)，\(H_b(x)=\texttt{hit}(B,\uparrow b,x)\)。两者均已由原表和 \(B\) 确定。下标 \(b\) 取真正的旧序数，\(\uparrow b\) 表示加底后的非底记号。
* \(C(a,x)\) 表示 \(x\) 的本次名字小于 \(\uparrow a\)，并且它的全部实际槽名都严格小于 \(a\)。
* \(J(a,g)\) 表示 Issued \(a,g\)，且 \(g\) 的定义域是旧头部的全部自然数。写 \(x\in_*g\) 表示有一个数 \(j\) 使 \(\texttt{At}(g,j,x)\)。由 [R5WDescentNames.issued_unique](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WDescentNames.lean)，对同一 \(a\) 至多有一个 \(g\)。
* \(L(a)\) 表示 \(a>0\)，且此前每个切口都保留 \(a\)。没有较早切口时只要求正号。

原来的保留位记 \(A(a)\)。原来的选择条件是
\[
       \mathrm{pick}(x)=I(x)\ \lor\
                         \exists b\,(A(b)\land H_b(x)).
\]
代入签发条件，所需等式为
\[
 A(a)\ \longleftrightarrow\
 L(a)\land \exists g\big[J(a,g)\land
               \forall x\in_*g\ (C(a,x)\land\mathrm{pick}(x))\big].       \tag{1}
\]
同一 \(x\) 至多有一个命中的 \(b\)，因为 [hit_bad_name](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WRegisterEquations.lean) 直接给出原表的名字是 \(\uparrow b\)。

定义两个不读当前签发位的谓词
\[
\begin{aligned}
 G(a)&=L(a)\land \exists g\big[J(a,g)\land
     \forall x\in_* g\big(C(a,x)\land(I(x)\lor\exists b\,H_b(x))\big)\big],\\
 D(a,b)&=\exists g\,\exists x\in_*g\,
             \big(J(a,g)\land\neg I(x)\land H_b(x)\big).
\end{aligned}
\]
于是 (1) 对任何 \(A\) 都等价于
\[
                A(a)\quad\longleftrightarrow\quad
                   G(a)\land\forall b\,(D(a,b)\to A(b)).          \tag{2}
\]
由 (1) 到 (2)，对 \(D\) 的见证用签发唯一性换回同一 \(g\)，再用命中名字唯一性确定确切的 \(b\)。由 (2) 到 (1)，若 \(I(x)\) 不成立，\(G(a)\) 给出一个命中，此时 \(D(a,b)\) 成立，于是所需的 \(A(b)\) 已有。只有 \(G(a)\) 为真时才需要这一依赖族，在该情形它确有 \(b<a\)。证明下面的存在性甚至不需要使用此下降。

## 2. 用一个有界公式解 (2)

定义 \(A_*(a)\) 如下。不存在一个旧头部对象 \(p\) 和一个内部自然数 \(l\)，使

1. \(p\) 是定义域为 \(l+1\) 的函数图，取值都是旧序数，\(p(0)=a\)。
2. 对每个 \(k<l\) 有 \(D(p(k),p(k+1))\)。
3. \(\neg G(p(l))\)。

这个定义对外域是一个有界式。具体地，\(p,g,x\) 限于旧载体，\(l,k\) 限于 \(\omega\)，\(a,b\) 限于旧高度，较早事件限于已有事件界。函数图、域、后继和条目的核对可用原头部内的公式相对化，或直接用 HullCatalog.on_def、at_def 和数序读法。\(I,H,C,L,J\) 的有界读法分别在 R5WRegisterRule.initial_def、Field.hit、mother_def 和 accept_def 中。这里只使用母项的两项名字比较，不使用尚未算出的当前保留位。把可读的历史位表当作参数，继续保持 R5WLogicTable.Low 的一致性。

**路径等式。** \(A_*\) 满足 (2)。若 \(G(a)\) 为假，单点路径已否定 \(A_*(a)\)。若 \(D(a,b)\) 且 \(A_*(b)\) 为假，对后者的见证在前面添 \(a\)，仍得旧头部对象。反向若有失败路径，长度零时直接否定 \(G(a)\)，否则去掉第一点便得到某个 \(b\) 的失败路径。这里不把一条内部路径识别成外部的有限序列。添头和去头都只把一个**现成**的旧函数图按数后继作重编号。添头取原图各 \((j,v)\) 的像 \((j+1,v)\)，另加 \((0,a)\)。去头在正下标处反取唯一前驱。两者用旧头部自身的分离、替换、配对与并即可，包括 \(l\) 非标准的情形。新边的判断在外域进行，不需要旧头部存有整张 \(D\) 关系。

若已有另一份有界定义的解，取两份解不同的最小 \(a\)。在这里 \(G(a)\) 必为真，所有依赖均指向更小的 \(b\)，故 (2) 不许首差。最小性的依据是外域中已有的旧高度及对有界式的分离和正则性，不需要外部良基性。此唯一性仅用于对照，下面只要路径等式。

## 3. 三相时钟

对每个实际事件 \(e\)，把原先的「准备、每个名字各自一个签发槽、合并」改成三个位置 \(u=0,1,2\)。位表仍是 \((\text{时刻},\text{旧对象})\) 上的一个谓词。旧对象用作本次返回值的地址。

|相位|在旧对象 \(x\) 处写入|
|---|---|
|0| \(I(x)\) |
|1| 若 \(x\) 是旧序数 \(a\) 所代表的对象，写 \(A_*(a)\)。其他对象写假 |
|2| 从第 0 相和第 1 相读出 (1) 上面的 \(\mathrm{pick}(x)\) |

故 \(\texttt{kept}(W,a,e)\) 改为 \(W(\mathrm{tick}(e,1),\mathrm{obj}(a))\)，不再把名字编码到时刻里。签发相按 §2 的路径式，从此前的合并位和签发位重新读 \(G,D\)，无需等待本次其它名字的结果。于是三个相位的规则只读严格更早的时刻。以原始 R5WLogic 的 Low 规则构造完整图和带界前缀图。第 0、2 相分别满足原来的 prep_eq、merge_eq。第 1 相由路径等式和第 0 相的结果满足原来的 kept_eq 及 request。旧的 mother_prior 不再作为新时钟的引理使用。

设原始事件由五行之一、\(n+1\) 个价格坐标和左右标记 \(\delta\) 组成。保留五行、全部 \(n+1\) 个价格坐标，只把最后坐标 \(z\) 改写为
\[
   \mathrm{side}(\mathrm{side}(\mathrm{side}(z,\delta),
                    \lfloor u/2\rfloor),\,u\bmod2).
\]
[side](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WClock.lean) 表示在旧头部取 \(2z+b\) 的有序对计分。由 side_lt 反复应用，对整个三相时间轴严格保序。由 [side_eval](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WClockRead.lean) 反复应用，对原价格的有界读法得到新时刻的有界读法。原 Chart 中的 cutDigits 已经使用了一次 side，所以对这份坐标只再用两次。它是实际旧序数而非额外顶点。若只保存了 Axis 上的图，则在旧序数坐标上限制该图，再按原来的 old_point 注入即可。事件代码仍取相位 0 的时刻。此法在 \(n=0\) 也适用。

## 4. 执行后仍需相同的几项比较

这里不能只从「解出 (1)」就断言后文维持。后文有些地方会比较两张原表在同一位图或截断位图上的**规则**。逐项处理如下。

* **共同的早前缀。** [R5WChartPrefix](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WChartPrefix.lean) 比较两份时钟直到共同中点。准备位、合并位及以前切口的所有签发位仍由相同的三相地址读取。同一 \(a\) 的读口现在是 \(\mathrm{obj}(a)\)，两边完全相同。共同前缀上的两份原表、优先关系、数域和实际槽读法一致，故对同一输入历史 \(W\)，\(G,D\) 一致。路径条件只量化同一个旧头部的函数图，所以 \(A_*\) 一致。因此 forward、共同图的相干性和中点以前的相同保留及选择成立。这里允许 \(W\) 为任意输入历史。
* **用等效表替换一部分未参与的记录。** [R5WSelectionRun.Covers.run](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WSelectionRun.lean) 中假设 \(W\) 为原表的完整运行，两张原表的第一事件相同，且对每事件的 \(\mathrm{base}(W,e)\) 成员，两表的名字、键一致。原有的 base、hit、initial 一致性证明照用。具体地，所有命中或初选对象都必为该 base 的成员，故它们的名字也一致。检验 \(G(a)\) 时，某个母项若连 \(I(x)\lor\exists b\,H_b(x)\) 也不满足，两边均失败，无需检验其名字。其余母项既已命中或初选，\(C(a,x)\) 在两边相同。\(D(a,b)\) 也相同。于是整个路径条件在两边等价。把 \(W\) 截断到签发相位以前时，所有 \(G,D\) 的历史读口已经保留，故等价性在该截断上仍成立。这给出了原证明最后借用 mother_prior 的那一步的替换。准备相和合并相的规则比较不受影响。
* **首事件的独立性。** R5WRegisterBottom.sameBottom 原先是取最早不同名字。它只用到了 request、first_picked 和集合可定义性。三者均已得到。也可用同样的 \(G,D\) 相同直接证明。R5WRegisterCarrier 的 register、R5WArrivalsRule 的保留归纳则直接应用 (1)。
* **跨事件读取和界。** 凡调用 flags、kept_def、table，只是用旧序数的有界项代替原来的常数 \(\omega\) 作旧对象实参。该项取值在旧载体内。所有跨事件的时刻严格号、准备早于合并、合并不早于事件内部的任何相位均仍成立。原来关于单个切口内不同签发名字具有不同时刻的独立叙述（R5WClockRun.issue_schedule、R5WDescentGrid.gridIssue）在新时钟上不成立，亦不用于这些结论。保留的是 [R5WDescentNames.issueAbove](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WDescentNames.lean) 的**名字**不等式。它以任意模型维数为参数，直接由头部有界性获得，母项的实际槽名仍旧严格较小。
* **时间表存在。** [R5WRegisterGrid.five](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WRegisterGrid.lean) 的证明只需先有针对当前外部有限行数的一幅网格及一份同维较晚日程。把其中的 \(n+2\) 换为 \(n+1\)，相应模型由 \(\texttt{Thin.Model true (n+1)}\) 换为 \(\texttt{Thin.Model true n}\)。[R5WClockGrid.fresh](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WClockGrid.lean) 已对任意外维数和有限行数证明此事。五行仍由 0 至 4 号行组成，表格中未使用的位置仍照样计算一条空规则。R5WLogicBuild 的 Layout.extend、done_def 及 finish 都只看实际数据、位置的严格不等式及 Low。故整个运行图、清洁性与全部较早图在以后位置可读的结论一并得到。

原论证中正价格的分组、每组的局部排序、字母价格的被选条件、各事件的先后关系和发行名字的严格不等式均未改动。R5WLimitsAxis 继续在原来的逻辑事件坐标上判断是否有共尾坐标，事件集的顺序和访问均未改，实际物理网格仅通过准备位的编码和运行图读取使用。若构造时还用到单点表，按相同的三相约定取其时刻即可。

## 5. 给出的降维界

对 [decoder_programs](decoder_programs.md) 的固定两个程序，按上述改写使用原本 \(n+1\) 个价格坐标的所有归纳论证。把软件声明中「价格坐标数」与「实际包的维数」拆为两个参数，后者取 \(n+1\)。不缩短前者，末次价格组照常存在。改动的对象是为取得原有签发等式而使用的位表规则。新的低维模型仍是原来的完整 Thin 模型。于是按这份移植，得到这两个程序在 \(\texttt{Thin.Model true n}\) 中的域内归纳。接[有限辅助证明](auxiliary_input.md)、[反向编译](reverse_compiler.md)和[直接 MAX 标记](max_fair.md)，实际键长为 \(n+2\)，首标号变为
\[
                       D_Y(\omega^{n+2}\cdot5+9).
\]
应用同一原生加幂插入，亦可把该标号作为对应的最大像。

这里需要区分几层证据。路径等式和三相编码本身在上面给出直接证明，并且不涉及任何对非标准路径作外部归纳。最后把原来以同一参数书写的深层依赖全部拆开，属于对外部形式证明的纸面移植。本稿没有实际重建所有被改签名的 Lean 文件。因此建议报告时保留 [MAX 稿](max_fair.md) 不依赖本项改写的备用上界，将这里的新上界作为可单独核查的进一步推导。

## 6. 有限关系检验

从包根目录运行 `python3 -m experimental.issue_paths`。在[程序](issue_paths.py)的 10000 个有限输入上，原来的逐个签发和从所有失败点反向作路径闭包得到相同的保留位。测试故意包括缺失签发、负命中、过大名字及过大槽号等情况。这只核对逻辑等价的有限实例，非标准长度的情形用第 2 节的图首尾操作。
