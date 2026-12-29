# 从有限带下降记录有效取得真正的弱 ω-Y 标号

本篇处理反方向的一段接口。使用 Phyrion1343 的 [WO-PTO-Lean 固定版本](https://github.com/Phyrion1343/WO-PTO-Lean/tree/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth)，所有文件名均指该版本。使用无抽取、弱岩浆的 \(\omega\)-Y。下面给出的算法是有限证书枚举，运行量可能极大。

**引理。** 对任意固定的正键长 \(K\) 和正带数 \(r+1\)，若逐步给出
\[
           1=x_0>_F x_1>_F\cdots>_F x_m
\]
的有限降列，\(F=\texttt{Fair.Lt}\ K\ r\)，则有一个对 \(K,r\) 一致的算法，依次输出严格下降的真实标准 Y 词，全部小于 \((1,K+3)\)。每步只需已给出的历史。可任意增加历史，不需要预知总长度。算法也适用于任一给定的合法有限正图演化，只要每次请求下标都严格早于原下标搬移后的位置。

此处的结论是**可计算的历史标号**，比引用序型不等式多一步。由此还可用[历史表方法](../full/stacks.md)得到真正的保序嵌入。要把这个结论用于原题的反向嵌入，还需要一个算法把 BT 下降历史送到这样的有限带记录。文末辨明这个接口，后续的[反向编译](reverse_compiler.md)给出一条纸面构造。

## 1. 有限图上的比较和移动

[FairStage](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/OmegaPTO/FairStage.lean) 的第 \(m\) 阶段只有有限个点。每个实际键的有限号不晚于左端点，其余坐标是顶号。因此阶段的全部关系可逐项存为布尔表。查询队列是显式的自然数函数。[FairSchedule](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/OmegaPTO/FairSchedule.lean) 对不合法请求改用永久初始请求。一次操作移位、抄录、改端点并在合法键上向下降闭包，全为有限计算。[FairOrder.lt_iff](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/OmegaPTO/FairOrder.lean) 说明按 \(x,y\) 中较大的自然编号跑到相应阶段就能判断 \(x<_F y\)。不需要判定某一条边是否**终将**出现。

接着用[两次支付的模拟](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/OmegaPTO/TableProgram.lean)。每个阶段保留一个有限场景，含一张最大键表 \(M\) 和代表原图各点的三元位置。两点初始图对应七点满表，带数为 \(2(r+1)+1\)，第 1 号原点的 \(A\) 位置为 6。一次原图移动在当前场景中对应两次 MAX 支付。枚举两个付款键，检查 [Scene.Two](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/OmegaPTO/TableScene.lean) 的有限条件。存在性用 \(\texttt{Sim.can_advance}\)，任选一对通过的解，\(\texttt{Sim.advance}\) 保证还可继续。不必一次选择一条无限的运行。

在一切有限演化中，把每次 \((c,u)\) 支付的旧位置映射
\[
       i\longmapsto i\ (i<c),\qquad i\longmapsto i+u-c\ (i\ge c)
\]
复合成 \(e\)。由[TableTravel](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/OmegaPTO/TableTravel.lean)，所有原点的 \(A\) 位置正按 \(e\) 搬动。新的查询 \(x_{j+1}<_F x_j\) 出现时，把场景运行到两个编号都已出生的阶段。新的 \(A\) 位置 \(a'\) 满足 \(a'<e(a)\)，其中 \(a\) 是上次的已标记位置。


## 2. 为什么标记条件有有限证书

在 [HelperReset.Marked](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/OmegaPTO/HelperReset.lean) 中，给定带数、键长、有限表和要标记的点，证书由一座有限山、一份登记表 \(D\)、两个物理位置及 \(\texttt{Tracks}\) 组成。写法中有定义在所有自然数和所有键上的函数，但有如下有限化。

1. 山由一个实际有限正整数词确定，用原生 \(\texttt{build}\) 核对。每行的 \(\texttt{Row}\) 是[有限支撑的自然数系数向量](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OmegaY/Rows.lean)。比较、抬行、坐标及有无超过维数的非零系数都是有限操作。实际路径可用逐边的有限见证，列号严格变化，或直接按所在山与给定行检查。
2. 登记表中的 \(\texttt{active}(i,j,s,x)\) 由 [Clean.legal](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/OmegaPTO/TableClean.lean) 限制。\(i\) 在带数内，\(j<K\)，\(x<n\)，\(s\) 是自身的第 \(j\) 个前缀且满足 \(\texttt{Fits}\ x\)。这只有有限多种。带数以外的条目全部置假。\(D.C\) 只登记前 \(n\) 个点，\(D.T,D.R\) 只登记活动格。其余位置填缺省值。必须活动的 \(\texttt{Ticket}\) 来自有限表的一条非空边和它的某个前缀，\(\texttt{Joined}\) 只检查有限图。
3. [Ledger](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/OmegaPTO/TableHeads.lean) 中要求首段有序或嵌套的条件只读到被检查的前缀，故枚举实际活动前缀对即可。每个格的行系数约束、安装位置、覆盖路径和同名约束都只涉及这些数据。
4. [Tracks](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/OmegaPTO/RowFields.lean) 的 \(\texttt{field}\) 是有限山的一组列，\(\texttt{gear}\) 只需前 \(n\) 个有限支撑行。每份 \(\texttt{Bundle}\) 只有有限多个列号及指定行上的路径。\(\texttt{Head}\) 与 \(\texttt{Uses}\) 只增加语义点和由活动格读出的头。可以同时枚举这些证书，不必判定任意无限族是否有解。

还可把行的枚举限制在所在山出现过的行。活动格的 \(D.R\) 由 \(\texttt{Covers.peak.occurs}\) 保证出现，技术行由 \(\texttt{Technical.last}\) 保证出现。比较行峰时也只需检查实际出现的行。

所以给定一个有限表与一个位置，满足 \(\texttt{Marked}\) 的「标准 Y 词、证书」可有效枚举。算法只需要可枚举性。

## 3. 历史算法

初值可以直接写出，不用搜索。设 MAX 带数为 \(R=2(r+1)+1\)，取
\[
             v=(1,K+3)[R+34].
\]
确实，[PublicInitial.initial](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/OmegaPTO/PublicInitial.lean) 在点数 \(n\) 时直接选取第 \(R+6+4n\) 支。对 \(n=7\) 即 \(R+34\)。[HelperReset.begin_seven](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/OmegaPTO/HelperReset.lean) 把这个位置的 Layout 转为第 6 号点的标记。若要把证书一并保存在程序状态中，可固定该词只枚举证书。输出的历史首标号就是 \(v\)。在[对角词](cnf_upper.md)记法下，
\[
                v=D_Y\big(\omega^K\cdot(R+34)\big).
\]
种子的唯一价格是 \((0,K+1)\)，第一份降成 \((0,K)\)。此后每份都只把它的号后移并完整保留更早价格，故恰是所示对角表。

每次由 §1 得到有限演化和 \(a'<e(a)\) 后，从**上一次的词 \(v\)** 枚举所有非空实际下降路径，同时枚举新表在 \(a'\) 的证书。接受第一份通过的末词 \(v'\)，替换当前词和标号。枚举用长度、支号和所有有限数据的编码上界交错增加，不能先把一条无限分枝列表枚举完再换路径。

由[HelperTravel.simulate](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/OmegaPTO/HelperTravel.lean)及[Seven.canPay](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/OmegaPTO/Seven.lean)，任意满足标记条件的当前证书和任一给定的有限演化都存在这样的后继。关键是 \(\texttt{simulate}\) 所用的关系就是 §2 的 \(\texttt{Marked}\)，不必猜一个抽象的哨兵谓词或最小运行。即使中间没有图操作，只是标记点左移，也用同一定理。每轮搜索因此停机。输出有非空原生下降路径，严格较小。

## 4. 到原题还差的步骤

[3211 证明](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/PROOF.md)按 \(M_n=M[n]\) 分层，通过 [R5WCodeCofinal.Decoder.covers](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WCodeCofinal.lean) 给出一个可证良序呈示。在同层中用 [R5WCodeSearch](https://github.com/cw-ggg/Weak-Omega-Y-BTBMS-3211/blob/main/Proof/R5WCodeSearch.lean) 的 \(\texttt{seek}\) 查找标号，不必在无限多的历史中取最小序数。外层的数值比较由原表的语法序及编号打破平局。

在 [Gap.Challenge](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/Challenge.lean) 中，若已有一台**可执行**的应答机，把真实 BT 严格降列的每个新项传给机器即可。机器即使询问了较早的票，也能用最新一项回答，因为票来自已给出的下降历史。\(\texttt{Reached.respond}\) 给严格下降的端点。内部若有若干同端点的计算步，只递减其有限计数即可。取 \(K=n+3\)，上一节便给小于 \((1,n+6)\) 的真实 Y 标号。这将满足[历史表方法](../full/stacks.md)所需的输入。

但 \(\texttt{Realizes}\) 的原定义只给数学上的机器存在性。[CompAnswer](https://github.com/Phyrion1343/WO-PTO-Lean/blob/b4dc2463930f30eea58652e6055ad94e9380e1be/OneYTruth/Gap/CompAnswer.lean) 把 \(\texttt{Answer}\) 定为命题，内部有对所有回答同时选取下一端点的步骤。不能把它直接解释成一个程序。本篇的有效性结论止于前 3 节。第 4 节只给条件式接口。
